"""DriveLab clips: save short spans of a session on demand.

Two ways to record:
  CLIP  (button or key C): keeps a rolling buffer and saves `pre` seconds before the press and `post`
        seconds after it (default 10 s + 5 s). The clip is written once the `post` time has been simulated.
  REC   (button or key V): records from start to stop, streamed to disk while it runs.
Both stop cleanly on reset / world change / exit (a pending clip is saved with what exists, marked truncated).

Each clip is a folder  logs/<session>/clips/clipNNN_<label>_t<start>/  with
  telemetry.csv        the 50 Hz session columns (same header as the session's telemetry.csv), for the span
  substeps.csv.gz      every 0.5 ms physics substep (2 kHz): t, q, dq, applied torque, wanted torque per joint
                       (only if "2 kHz motor data" is on)
  clip.json            what / when / where (world, payload, policy), your label and note, a summary of the span
                       (speeds, tilt, self-gap, COM margin, torque saturation) and every event and joint-limit
                       episode that overlaps it

Time: sim seconds (the session's t). Paused time is not recorded.
"""

from __future__ import annotations

import csv
import gzip
import json
import math
import re
import threading
from collections import deque
from datetime import datetime
from pathlib import Path

import numpy as np

SUB_KINDS = ("q", "dq", "tau", "tau_wanted")


def _slug(s: str) -> str:
    s = re.sub(r"[^A-Za-z0-9_-]+", "_", (s or "").strip())[:40].strip("_")
    return s or "clip"


class ClipRecorder:
    def __init__(self, session: Path, cols: list[str], joints: list[str], meta: dict, sub_dt: float,
                 ring_s: float = 40.0):
        self.session = Path(session)
        self.dir = self.session / "clips"
        self.cols = list(cols)
        self.joints = list(joints)
        self.meta = dict(meta)
        self.ring_s = ring_s
        self.rows: deque = deque()                     # (t, row) at 50 Hz
        n = int(ring_s / sub_dt) + 64
        nj = len(self.joints)
        self.sub_t = np.zeros(n)
        self.sub_v = np.zeros((n, len(SUB_KINDS) * nj), np.float32)
        self.sub_i = 0                                 # next write position
        self.sub_n = 0                                 # filled entries
        self.sub_on = True
        self.k = 0
        self.pending: list[dict] = []
        self.rec: dict | None = None
        self.saved: list[dict] = []
        self.closed = False
        self.ix = {c: i for i, c in enumerate(self.cols)}
        self.meta_hooks: dict = {}                     # {"evlog": EventLog, "jlog": JointLimitLog} set by DriveLab
        self.lock = threading.Lock()
        self.writers: list[threading.Thread] = []

    # ------------------------------------------------------------------ feeding
    def push_row(self, t: float, row: list):
        self.rows.append((t, row))
        while self.rows and t - self.rows[0][0] > self.ring_s:
            self.rows.popleft()
        if self.rec is not None:
            self.rec["w"].writerow(row)
            self.rec["n_rows"] += 1
            self.rec["t_end"] = t
            self.rec["rows_for_summary"].append(row)
        for c in list(self.pending):
            if t >= c["t_press"] + c["post"] - 1e-9:
                self._save_clip(c, truncated=False)

    def push_sub(self, t: float, q, dq, tau, tau_wanted):
        v = np.concatenate([q, dq, tau, tau_wanted]).astype(np.float32)
        i = self.sub_i
        self.sub_t[i] = t
        self.sub_v[i] = v
        self.sub_i = (i + 1) % len(self.sub_t)
        self.sub_n = min(self.sub_n + 1, len(self.sub_t))
        if self.rec is not None and self.rec.get("gz") is not None:
            self.rec["sub_buf"].append((t, v))
            if len(self.rec["sub_buf"]) >= 400:
                self._rec_flush_sub()

    # ------------------------------------------------------------------ requests
    def request_clip(self, t_now: float, pre: float, post: float, label: str = "", note: str = ""):
        pre = max(0.5, min(float(pre), self.ring_s - 5.0))
        post = max(0.0, min(float(post), 60.0))
        self.k += 1
        c = {"id": self.k, "kind": "clip", "label": label, "note": note, "t_press": t_now, "pre": pre, "post": post,
             "wall_press": datetime.now().isoformat(timespec="seconds")}
        self.pending.append(c)
        print(f"[clip] #{self.k} '{label or 'clip'}' at t={t_now:.2f}s: saving {pre:g}s before + {post:g}s after", flush=True)
        if post == 0:
            self._save_clip(c, truncated=False)
        return self.k

    def rec_start(self, t_now: float, label: str = "", note: str = ""):
        if self.rec is not None:
            return self.rec["id"]
        self.k += 1
        name = f"clip{self.k:03d}_{_slug(label or 'rec')}_t{t_now:08.2f}"
        out = self.dir / name
        out.mkdir(parents=True, exist_ok=True)
        f = open(out / "telemetry.csv", "w", newline="")
        w = csv.writer(f)
        w.writerow(self.cols)
        gz = None
        if self.sub_on:
            gz = gzip.open(out / "substeps.csv.gz", "wt", newline="", compresslevel=3)
            csv.writer(gz).writerow(self._sub_header())
        self.rec = {"id": self.k, "kind": "rec", "label": label, "note": note, "name": name, "out": out, "f": f, "w": w,
                    "gz": gz, "sub_buf": [], "n_sub": 0, "n_rows": 0, "t_start": t_now, "t_end": t_now,
                    "wall_start": datetime.now().isoformat(timespec="seconds"), "rows_for_summary": []}
        print(f"[rec] #{self.k} '{label or 'rec'}' started at t={t_now:.2f}s -> {out}", flush=True)
        return self.k

    def rec_stop(self, reason: str = "stopped"):
        r = self.rec
        if r is None:
            return None
        self._rec_flush_sub()
        r["f"].close()
        if r["gz"] is not None:
            r["gz"].close()
        self.rec = None
        info = self._write_meta(r["out"], {
            "id": r["id"], "kind": "rec", "name": r["name"], "label": r["label"], "note": r["note"],
            "t_start": round(r["t_start"], 4), "t_end": round(r["t_end"], 4),
            "duration_s": round(r["t_end"] - r["t_start"], 3), "wall_start": r["wall_start"],
            "stop_reason": reason, "rows": r["n_rows"], "substeps": r["n_sub"],
        }, r["rows_for_summary"])
        print(f"[rec] #{r['id']} saved {info['duration_s']:.1f}s ({r['n_rows']} steps) -> {r['out']}", flush=True)
        return info

    def close(self, reason: str = "session ended"):
        if self.closed:
            return
        for c in list(self.pending):
            self._save_clip(c, truncated=True)
        self.rec_stop(reason)
        for w in self.writers:                     # let clip files finish before the session moves on / exits
            w.join(timeout=30)
        self.closed = True

    # ------------------------------------------------------------------ saving
    def _sub_header(self):
        return ["t"] + [f"{k}_{j}" for k in SUB_KINDS for j in self.joints]

    def _rec_flush_sub(self):
        r = self.rec
        if r is None or r["gz"] is None or not r["sub_buf"]:
            return
        w = csv.writer(r["gz"])
        for t, v in r["sub_buf"]:
            w.writerow([f"{t:.4f}"] + [f"{x:.4g}" for x in v])
        r["n_sub"] += len(r["sub_buf"])
        r["sub_buf"] = []

    def _save_clip(self, c: dict, truncated: bool):
        """Cut the span out of the buffers now (fast), write the files in a background thread so the
        simulation does not stall (writing 15 s of 2 kHz data takes about a second)."""
        if c in self.pending:
            self.pending.remove(c)
        t0, t1 = c["t_press"] - c["pre"], c["t_press"] + c["post"]
        rows = [row for t, row in self.rows if t0 - 1e-9 <= t <= t1 + 1e-9]
        if not rows:
            print(f"[clip] #{c['id']}: nothing recorded in that span (paused?) - not saved", flush=True)
            return
        ts = float(rows[0][self.ix["t"]]), float(rows[-1][self.ix["t"]])
        sub_t = sub_v = None
        if self.sub_on and self.sub_n:
            n = len(self.sub_t)
            idx = (self.sub_i - self.sub_n + np.arange(self.sub_n)) % n
            m = (self.sub_t[idx] >= t0 - 1e-9) & (self.sub_t[idx] <= t1 + 1e-9)
            sub_t, sub_v = self.sub_t[idx[m]].copy(), self.sub_v[idx[m]].copy()
        name = f"clip{c['id']:03d}_{_slug(c['label'])}_t{ts[0]:08.2f}"
        out = self.dir / name
        head = {"id": c["id"], "kind": "clip", "name": name, "label": c["label"], "note": c["note"],
                "t_press": round(c["t_press"], 4), "pre_s": c["pre"], "post_s": c["post"],
                "t_start": round(ts[0], 4), "t_end": round(ts[1], 4), "duration_s": round(ts[1] - ts[0], 3),
                "wall_press": c["wall_press"], "truncated": truncated, "rows": len(rows),
                "substeps": 0 if sub_t is None else int(len(sub_t))}
        links = (self._events_in(ts[0], ts[1]), self._joint_eps_in(ts[0], ts[1]))
        th = threading.Thread(target=self._write_clip, args=(out, head, rows, sub_t, sub_v, links), daemon=False)
        th.start()
        self.writers = [w for w in self.writers if w.is_alive()] + [th]

    def _write_clip(self, out, head, rows, sub_t, sub_v, links):
        try:
            out.mkdir(parents=True, exist_ok=True)
            with open(out / "telemetry.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(self.cols)
                w.writerows(rows)
            if sub_t is not None and len(sub_t):
                with gzip.open(out / "substeps.csv.gz", "wt", newline="", compresslevel=3) as gz:
                    w = csv.writer(gz)
                    w.writerow(self._sub_header())
                    for t, v in zip(sub_t, sub_v):
                        w.writerow([f"{t:.4f}"] + [f"{x:.4g}" for x in v])
            info = self._write_meta(out, head, rows, links)
            print(f"[clip] #{head['id']} saved {info['duration_s']:.1f}s"
                  f"{' (truncated)' if head['truncated'] else ''} -> {out}", flush=True)
        except Exception as e:                     # never take the simulator down
            print(f"[clip] #{head['id']} could not be saved: {e}", flush=True)

    def _write_meta(self, out: Path, head: dict, rows: list, links=None) -> dict:
        t0, t1 = head["t_start"], head["t_end"]
        ev, jeps = links if links is not None else (self._events_in(t0, t1), self._joint_eps_in(t0, t1))
        meta = {**head, **self.meta, "session": self.session.name, "folder": str(out),
                "summary": self._summary(rows), "events": ev, "joint_limit_episodes": jeps}
        (out / "clip.json").write_text(json.dumps(meta, indent=1, default=str))
        short = {k: meta[k] for k in ("id", "kind", "name", "label", "note", "t_start", "duration_s", "folder")}
        short["n_events"] = len(meta["events"])
        short["n_joint_eps"] = len(meta["joint_limit_episodes"])
        short["summary"] = meta["summary"]
        with self.lock:
            self.saved.append(short)
            self.saved = self.saved[-30:]
        return meta

    # ------------------------------------------------------------------ summary of a span
    def _col(self, rows, name):
        i = self.ix.get(name)
        if i is None:
            return []
        out = []
        for r in rows:
            try:
                out.append(float(r[i]))
            except (TypeError, ValueError):
                pass
        return out

    def _summary(self, rows: list) -> dict:
        if not rows:
            return {}
        vx, vy = self._col(rows, "vx_b"), self._col(rows, "vy_b")
        sp = [math.hypot(a, b) for a, b in zip(vx, vy)]
        roll, pitch = self._col(rows, "roll_deg"), self._col(rows, "pitch_deg")
        gaps = [g for c in self.cols if c.startswith("gap_legs_") for g in self._col(rows, c)]
        s = {"steps": len(rows),
             "speed_max_mps": round(max(sp), 3) if sp else None,
             "speed_mean_mps": round(sum(sp) / len(sp), 3) if sp else None,
             "cmd_vx_range": [min(self._col(rows, "cmd_vx") or [0]), max(self._col(rows, "cmd_vx") or [0])],
             "roll_range_deg": [round(min(roll), 2), round(max(roll), 2)] if roll else None,
             "pitch_range_deg": [round(min(pitch), 2), round(max(pitch), 2)] if pitch else None,
             "min_self_gap_cm": round(min(gaps), 2) if gaps else None}
        # wheels off the ground (share of steps per wheel)
        off = {}
        for leg in ("FL", "FR", "RL", "RR"):
            w = self._col(rows, f"wheel_{leg}")
            if w:
                off[leg] = round(100 * sum(1 for x in w if x < 0.5) / len(w), 1)
        s["wheel_off_ground_pct"] = off
        # torque saturation share per joint (request clipped by > 1 % of peak)
        peak = {"hip": 40.0, "thigh": 40.0, "calf": 80.0, "wheel": 14.0}
        sat = {}
        for j in self.joints:
            a, b = self._col(rows, f"tau_{j}"), self._col(rows, f"tau_wanted_{j}")
            if a and b:
                lim = 0.01 * peak.get(j.split("_")[1], 40.0)
                sat[j] = round(100 * sum(1 for x, y in zip(a, b) if abs(y - x) > lim) / len(a), 1)
        s["torque_clipped_pct"] = {k: v for k, v in sat.items() if v > 0}
        return s

    # ------------------------------------------------------------------ links to events / joint log
    def _events_in(self, t0, t1):
        lg = self.meta_hooks.get("evlog")
        if lg is None:
            return []
        out = []
        for e in lg.events:
            a = e["t_onset_s"]
            b = e.get("t_end_s") if e.get("t_end_s") is not None else e.get("last_t", a)
            if a <= t1 and b >= t0:
                s = lg.summary(e)
                out.append({k: s[k] for k in ("id", "name", "kind", "title", "label", "t", "dur_ms", "open")})
        return out

    def _joint_eps_in(self, t0, t1):
        jl = self.meta_hooks.get("jlog")
        if jl is None:
            return []
        out = []
        p = getattr(jl, "path", None)
        if p is not None and Path(p).is_file():
            for line in Path(p).read_text().splitlines():
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r["t_start"] <= t1 and r["t_end"] >= t0:
                    out.append({k: r.get(k) for k in ("joint", "kind", "t_start", "t_end", "duration_s",
                                                      "worst_name", "worst")})
        for (i, kind), ep in getattr(jl, "open", {}).items():
            if ep["t_start"] <= t1:
                out.append({"joint": ep["joint"], "kind": kind, "t_start": ep["t_start"], "t_end": None,
                            "still_open": True})
        return out

    # ------------------------------------------------------------------ UI state
    def state(self, t_now: float):
        return {"pending": [{"id": c["id"], "label": c["label"],
                             "remaining_s": round(max(0.0, c["t_press"] + c["post"] - t_now), 1)} for c in self.pending],
                "rec": None if self.rec is None else {"id": self.rec["id"], "label": self.rec["label"],
                                                      "elapsed_s": round(t_now - self.rec["t_start"], 1)},
                "sub_on": self.sub_on,
                "saving": sum(1 for w in self.writers if w.is_alive()),
                "saved": [{k: c[k] for k in ("id", "kind", "name", "label", "duration_s", "n_events", "n_joint_eps",
                                             "folder")} for c in list(self.saved)[-12:]]}
