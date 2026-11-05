#!/usr/bin/env python3
"""Early-exit sidecar for an it15 training job. Stdlib only: it runs on the
compute node's host python, beside the containerised trainer.

    monitor.py --log <trainer stdout> --status <status.json> --match <pgrep -f pattern>
               [--ckpt_dir_glob <glob of the run's log dir>]

It parses the rsl_rl console blocks and the "[cat] it=N" lines and stops the
trainer (SIGINT, then TERM, then KILL) on the first rule that fires:

  nan               20 or more [nan_guard] hits.
  collapse          after it 150, rolling-50 mean episode length below 0.5 x
                    its best rolling-50 value (the policy is falling).
  speed_regression  after it 600, rolling-200 directional_progress below
                    0.85 x its best rolling-200 value since it 300. This is the
                    failure it14 hit: a hardware term eating forward speed.
  std_growth        action std above 0.85 for 50 iterations (the cap is 0.8;
                    above ~0.8 the deterministic policy slows, handover §3.4).
  stalled           no new iteration for 20 minutes.
  eval_regression   (with --eval_dir, it16) the last 3 in-job evals at or after
                    it 1000 all have a 0 kg 100 m time missing or more than
                    --eval_margin s slower than the warm start's (eval_ref.json).
  converged         after it 3000, rolling-300 calf share above the CaT speed
                    limit and past the stop both below 2e-4, and progress within
                    0.97 of its best. Waits for the next model_N.pt so nothing
                    trained is lost.

Every pass rewrites --status with the latest values, so progress can be read
from the login node without parsing the log.
"""

import argparse
import glob
import json
import os
import re
import signal
import subprocess
import sys
import time
from collections import deque

ITER = re.compile(r"Learning iteration (\d+)/(\d+)")
# Dhav1wVelocityRunner's console block (lower-case keys, reward terms under
# "Episode Reward" by bare name); the rsl_rl default spellings also match.
FIELDS = {
    "ep_len": re.compile(r"mean episode length:\s+(-?[\d.]+)", re.I),
    "progress": re.compile(r"(?:^|\s|/)directional_progress:\s+(-?[\d.]+)"),
    "std": re.compile(r"mean action std:\s+(-?[\d.]+)", re.I),
    "reward": re.compile(r"mean reward:\s+(-?[\d.]+)", re.I),
    "speed_cap_x": re.compile(r"speed_levels/speed_cap_x:\s+(-?[\d.]+)"),
}
CAT = re.compile(r"\[cat\] it=(\d+) (.*)")
NAN = re.compile(r"\[nan_guard\]")


class Rolling:
    def __init__(self, n):
        self.q = deque(maxlen=n)

    def add(self, v):
        self.q.append(v)

    def full(self):
        return len(self.q) == self.q.maxlen

    def mean(self):
        return sum(self.q) / len(self.q) if self.q else None


def eval_verdict(eval_dir, margin=1.0, min_it=1000, window=3):
    """eval_regression if the last ``window`` evals from ``min_it`` on are all
    unfinished or ``margin`` s slower than the reference; else None."""
    try:
        ref = json.load(open(os.path.join(eval_dir, "eval_ref.json")))["t100"].get("0kg")
    except (OSError, ValueError, KeyError):
        return None
    if ref is None:
        return None
    rows = []
    for path in glob.glob(os.path.join(eval_dir, "eval_*.json")):
        tag = os.path.basename(path)[5:-5]
        if tag.isdigit() and int(tag) >= min_it:
            try:
                rows.append((int(tag), json.load(open(path))["t100"].get("0kg")))
            except (OSError, ValueError, KeyError):
                pass
    rows.sort()
    last = rows[-window:]
    if len(last) == window and all(t is None or t > ref + margin for _, t in last):
        return "eval_regression"
    return None


class Monitor:
    def __init__(self, std_max=0.85):
        self.std_max = std_max
        self.it = -1
        self.total = None
        self.nan_hits = 0
        self.ep_len = Rolling(50)
        self.progress = Rolling(200)
        self.over = Rolling(300)
        self.stop = Rolling(300)
        self.std_high = 0
        self.best_ep_len = None
        self.best_progress = None
        self.last = {}
        self.cat = {}
        self.pending = {}
        self.reason = None
        self.last_iter_time = time.time()

    def feed(self, line):
        """Parse one log line; returns a stop reason or None."""
        if NAN.search(line):
            self.nan_hits += 1
            if self.nan_hits >= 20:
                return "nan"
        m = CAT.search(line)
        if m:
            vals = dict(kv.split("=", 1) for kv in m.group(2).split())
            self.cat = {k: float(v) for k, v in vals.items()}
            self.over.add(self.cat.get("calf_over_vlim", 0.0))
            self.stop.add(self.cat.get("calf_past_stop", 0.0))
            return None
        m = ITER.search(line)
        if m:
            reason = self._close_block()
            self.it, self.total = int(m.group(1)), int(m.group(2))
            self.last_iter_time = time.time()
            return reason
        for key, rx in FIELDS.items():
            m = rx.search(line)
            if m:
                self.pending[key] = float(m.group(1))
        return None

    def _close_block(self):
        """Apply the rules to the block of the iteration just finished."""
        if self.it < 0 or not self.pending:
            self.pending = {}
            return None
        v, self.pending = self.pending, {}
        self.last = dict(v, it=self.it)
        if "ep_len" in v:
            self.ep_len.add(v["ep_len"])
            if self.ep_len.full():
                mean = self.ep_len.mean()
                self.best_ep_len = max(self.best_ep_len or mean, mean)
                if self.it >= 150 and mean < 0.5 * self.best_ep_len:
                    return "collapse"
        if "progress" in v:
            self.progress.add(v["progress"])
            if self.progress.full() and self.it >= 300:
                mean = self.progress.mean()
                self.best_progress = max(self.best_progress or mean, mean)
                if self.it >= 600 and mean < 0.85 * self.best_progress:
                    return "speed_regression"
        if "std" in v:
            self.std_high = self.std_high + 1 if v["std"] > self.std_max else 0
            if self.std_high >= 50:
                return "std_growth"
        if (self.it >= 3000 and self.over.full() and self.stop.full()
                and self.over.mean() < 2e-4 and self.stop.mean() < 2e-4
                and self.best_progress and self.progress.mean() >= 0.97 * self.best_progress):
            return "converged"
        return None

    def status(self):
        return {"iteration": self.it, "total": self.total, "reason": self.reason,
                "nan_hits": self.nan_hits, "last": self.last, "cat": self.cat,
                "rolling": {"ep_len_50": self.ep_len.mean(), "progress_200": self.progress.mean(),
                            "calf_over_vlim_300": self.over.mean(),
                            "calf_past_stop_300": self.stop.mean()},
                "best": {"ep_len_50": self.best_ep_len, "progress_200": self.best_progress},
                "updated": time.strftime("%Y-%m-%dT%H:%M:%S")}


def newest_ckpt(pattern):
    best = -1
    for path in glob.glob(os.path.join(pattern, "model_*.pt")):
        try:
            best = max(best, int(os.path.basename(path)[6:-3]))
        except ValueError:
            pass
    return best


def _ancestors():
    pids, pid = set(), os.getpid()
    while pid > 1:
        pids.add(pid)
        try:
            with open(f"/proc/{pid}/stat") as f:
                pid = int(f.read().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
    return pids


def trainer_pids(match):
    """pgrep -f, minus this process, its ancestors (a wrapper such as timeout
    or a shell carries the pattern in its argv too) and anything running
    monitor.py."""
    out = subprocess.run(["pgrep", "-f", match], capture_output=True, text=True).stdout.split()
    skip = _ancestors()
    keep = []
    for p in out:
        if int(p) in skip:
            continue
        try:
            with open(f"/proc/{p}/cmdline", "rb") as f:
                if b"monitor.py" in f.read():
                    continue
        except OSError:
            continue
        keep.append(p)
    return keep


def stop_trainer(match, log):
    pids = trainer_pids(match)
    log(f"stopping trainer pids {pids}")
    for sig, wait in ((signal.SIGINT, 90), (signal.SIGTERM, 30), (signal.SIGKILL, 0)):
        alive = []
        for pid in pids:
            try:
                os.kill(int(pid), sig)
                alive.append(pid)
            except ProcessLookupError:
                pass
        if not alive:
            return
        deadline = time.time() + wait
        while time.time() < deadline:
            if not any(os.path.exists(f"/proc/{p}") for p in alive):
                return
            time.sleep(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True)
    ap.add_argument("--status", required=True)
    ap.add_argument("--match", required=True, help="pgrep -f pattern for the trainer")
    ap.add_argument("--ckpt_dir_glob", default=None)
    ap.add_argument("--stall_s", type=float, default=1200)
    ap.add_argument("--poll_s", type=float, default=15)
    ap.add_argument("--std_max", type=float, default=0.85)
    ap.add_argument("--eval_dir_glob", default=None, help="glob of <run>/eval (it16)")
    ap.add_argument("--eval_margin", type=float, default=1.0)
    args = ap.parse_args()

    def log(msg):
        print(f"[monitor {time.strftime('%H:%M:%S')}] {msg}", flush=True)

    mon = Monitor(std_max=args.std_max)
    while not os.path.exists(args.log):
        time.sleep(args.poll_s)
    log(f"watching {args.log}")
    with open(args.log, errors="replace") as f:
        buf = ""
        while True:
            chunk = f.read()
            if chunk:
                buf += chunk
                *lines, buf = buf.split("\n")
                for line in lines:
                    reason = mon.feed(line)
                    if reason and not mon.reason:
                        mon.reason = reason
                        log(f"rule fired at it {mon.it}: {reason}")
            elif time.time() - mon.last_iter_time > args.stall_s and mon.it >= 0:
                mon.reason = mon.reason or "stalled"
            if args.eval_dir_glob and not mon.reason:
                for d in glob.glob(args.eval_dir_glob):
                    verdict = eval_verdict(d, args.eval_margin)
                    if verdict:
                        mon.reason = verdict
                        log(f"rule fired from {d}: {verdict}")
            if not trainer_pids(args.match) and mon.it >= 0:
                log("trainer gone; monitor exiting")
                break
            if mon.reason:
                if mon.reason == "converged" and args.ckpt_dir_glob:
                    dirs = glob.glob(args.ckpt_dir_glob)
                    start = max((newest_ckpt(d) for d in dirs), default=-1)
                    log(f"converged; waiting for a checkpoint after model_{start}")
                    while (max((newest_ckpt(d) for d in glob.glob(args.ckpt_dir_glob)), default=-1)
                           <= start):
                        time.sleep(args.poll_s)
                    time.sleep(60)
                with open(args.status + ".tmp", "w") as s:
                    json.dump(mon.status(), s, indent=1)
                os.replace(args.status + ".tmp", args.status)
                stop_trainer(args.match, log)
                break
            with open(args.status + ".tmp", "w") as s:
                json.dump(mon.status(), s, indent=1)
            os.replace(args.status + ".tmp", args.status)
            time.sleep(args.poll_s)
    with open(args.status + ".tmp", "w") as s:
        json.dump(mon.status(), s, indent=1)
    os.replace(args.status + ".tmp", args.status)
    return 0


if __name__ == "__main__":
    sys.exit(main())
