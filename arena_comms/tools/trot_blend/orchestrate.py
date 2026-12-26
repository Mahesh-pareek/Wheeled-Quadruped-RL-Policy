"""orchestrate.py: the fine-tuning loop for the trot net in the r51 blend.

    python orchestrate.py --work /workspace/trotloop [--parallel 5] [--envs 2048] [--stage-iters 400] [--cycles 2]
                          [--eval-par 2] [--eval-workers 6] [--time]

For each checklist item in order (stages.py) the loop
  1. scores the current best checkpoint (checklist.py; cached per checkpoint) and skips the item if it already passes;
  2. starts up to --parallel training runs on the GPU, one per variant, each from the current best checkpoint with
     the base recipe + every accepted stage's knobs + its own knobs (gate_stage.sh ft, checkpoint every 100);
  3. scores every 100th checkpoint as it appears (trot build + its blend with the r51 tree);
  4. accepts the first checkpoint that passes the stage's item without failing any item that passed before the stage,
     and stops the stage's other runs; if none does by --stage-iters, it takes the checkpoint with the best margin on
     the item among those without a regression, if it improves on the start; otherwise it keeps the start;
  5. moves on to the next item with the accepted checkpoint and its knobs.
After the 6 items it starts again (--cycles) with the items that still fail, and stops when all 6 pass.
Everything is resumable: state in WORK/loop/state.json, scores in WORK/loop/evals/<ckpt id>/checklist.json,
a readable log in WORK/loop/progress.md. Accepted builds: WORK/loop/accepted/<n>_<item>_<variant>_<iter>/{trot,blend}.
--time: start the 5 runs of the first stage for 30 iterations to measure the iteration time, then stop.
"""
import argparse, glob, hashlib, json, os, re, shutil, signal, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stages import BASE, STAGES          # noqa: E402
import blend as blend_mod                # noqa: E402
import trot_export                       # noqa: E402

LOCK = threading.Lock()


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


class Loop:
    def __init__(self, a):
        self.a = a
        self.W = os.path.abspath(a.work)
        self.code = os.path.join(self.W, "code")
        self.L = os.path.join(self.W, "loop")
        os.makedirs(os.path.join(self.L, "evals"), exist_ok=True)
        os.makedirs(os.path.join(self.L, "accepted"), exist_ok=True)
        self.state_f = os.path.join(self.L, "state.json")
        self.state = json.load(open(self.state_f)) if os.path.exists(self.state_f) else {
            "cycle": 0, "stage": 0, "warm": os.path.join(self.code, "warm", "trot_rollbank_100.pt"), "warm_label": "trot_rollbank_100",
            "knobs": {}, "accepted": [], "done_stages": []}
        self.pool = ThreadPoolExecutor(max_workers=a.eval_par)

    # ---------- bookkeeping ----------
    def save(self):
        with LOCK:
            tmp = self.state_f + ".tmp"
            json.dump(self.state, open(tmp, "w"), indent=1)
            os.replace(tmp, self.state_f)

    def log(self, msg):
        line = f"- {time.strftime('%d %b %H:%M:%S')} {msg}"
        print(line, flush=True)
        with LOCK:
            with open(os.path.join(self.L, "progress.md"), "a") as f:
                f.write(line + "\n")

    # ---------- scoring ----------
    def evaluate(self, ckpt, label):
        """checkpoint -> checklist.json (cached by the checkpoint's sha256)"""
        cid = sha(ckpt)[:16]
        d = os.path.join(self.L, "evals", cid)
        res = os.path.join(d, "checklist.json")
        if os.path.exists(res):
            return json.load(open(res))
        os.makedirs(os.path.join(d, "trot"), exist_ok=True); os.makedirs(os.path.join(d, "blend"), exist_ok=True)
        trot_export.export(ckpt, self.a.template, os.path.join(d, "trot", "policy.pt"), self.code)
        shutil.copy(self.a.deploy, os.path.join(d, "trot", "deploy.yaml"))
        blend_mod.build(self.a.r51, os.path.join(d, "trot", "policy.pt"), os.path.join(d, "blend", "policy.pt"), **self.a.blend_cfg)
        shutil.copy(self.a.deploy, os.path.join(d, "blend", "deploy.yaml"))
        json.dump({"ckpt": ckpt, "label": label, "sha256": sha(ckpt)}, open(os.path.join(d, "source.json"), "w"))
        cmd = [sys.executable, os.path.join(HERE, "checklist.py"), os.path.join(d, "trot"), os.path.join(d, "eval"),
               "--bt", self.a.bt, "--workers", str(self.a.eval_workers), "--label", label,
               "--blend-dir", os.path.join(d, "blend"), "--knee-bar", str(self.a.knee_bar)]
        with open(os.path.join(d, "checklist.log"), "w") as lg:
            r = subprocess.run(cmd, stdout=lg, stderr=subprocess.STDOUT)
        out = os.path.join(d, "eval", "checklist.json")
        if r.returncode != 0 or not os.path.exists(out):
            self.log(f"**eval failed** for {label} ({ckpt}); see {d}/checklist.log")
            return None
        cl = json.load(open(out)); cl["ckpt"] = ckpt; cl["id"] = cid
        json.dump(cl, open(res, "w"), indent=1)
        return cl

    @staticmethod
    def brief(cl):
        it = cl["items"]
        return " ".join(f"{k}:{'ok' if v['pass'] else 'FAIL'}({v['margin']:+.2f})" for k, v in it.items())

    # ---------- training ----------
    def run_dir(self, tag):
        ds = sorted(glob.glob(os.path.join(self.code, "logs", "him_rsl_rl", "mjlab", "stride_control", f"*_{tag}_ft")))
        return ds[-1] if ds else None

    def start(self, tag, knobs, iters, warm):
        env = dict(os.environ)
        for k in list(env):
            if k.startswith(("STRIDE_", "GATE_", "XTWC_")):
                del env[k]
        env.update(BASE); env.update(self.state["knobs"]); env.update(knobs)
        env.update(PYTHONPATH=self.code, MUJOCO_GL="egl", PYTHONUNBUFFERED="1", LC_ALL="C.UTF-8", SG_TAG=tag,
                   SG_WARM=os.path.relpath(warm, self.code) if warm.startswith(self.code) else warm,
                   STRIDE_SAVE_INTERVAL="100")
        logf = open(os.path.join(self.L, f"train_{tag}.log"), "a")
        p = subprocess.Popen(["bash", "gate_stage.sh", "ft", str(iters), str(self.a.envs), self.a.device], cwd=self.code,
                             env=env, stdout=logf, stderr=subprocess.STDOUT, start_new_session=True)
        return p

    @staticmethod
    def stop(p):
        if p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGTERM)
                p.wait(timeout=60)
            except Exception:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except Exception:
                    pass

    # ---------- one stage ----------
    def stage(self, si):
        item, variants = STAGES[si]
        cyc = self.state["cycle"]
        base_cl = self.evaluate(self.state["warm"], self.state["warm_label"])
        if base_cl is None:
            raise SystemExit("cannot score the start checkpoint")
        self.log(f"**cycle {cyc} stage {si + 1} `{item}`** start `{self.state['warm_label']}`: {self.brief(base_cl)}")
        if base_cl["items"][item]["pass"]:
            self.log(f"`{item}` already passes: stage skipped")
            return
        keep = [k for k, v in base_cl["items"].items() if v["pass"]]
        iters = self.a.stage_iters + 1                      # checkpoints 100, 200, ..., stage_iters
        runs = {}
        for name, knobs in variants[: self.a.parallel]:
            tag = f"c{cyc}s{si + 1}_{item}_{name}"
            runs[name] = {"tag": tag, "knobs": knobs, "p": self.start(tag, knobs, iters, self.state["warm"]), "seen": set()}
            self.log(f"started `{tag}`: {' '.join(f'{k}={v}' for k, v in knobs.items())}")
        futs, results, winner = {}, [], None
        while True:
            for name, r in runs.items():                    # new checkpoints -> scoring queue
                d = self.run_dir(r["tag"])
                if not d:
                    continue
                for f in glob.glob(os.path.join(d, "model_*.pt")):
                    n = int(re.search(r"model_(\d+)\.pt$", f).group(1))
                    if n == 0 or n % 100 or n in r["seen"]:
                        continue
                    s0 = os.path.getsize(f); time.sleep(2)
                    if os.path.getsize(f) != s0 or time.time() - os.path.getmtime(f) < 20:
                        continue                            # still being written
                    r["seen"].add(n)
                    label = f"{r['tag']}_{n}"
                    futs[self.pool.submit(self.evaluate, f, label)] = (name, n, f, label)
            for fu in [x for x in futs if x.done()]:
                name, n, f, label = futs.pop(fu)
                cl = fu.result()
                if cl is None:
                    continue
                reg = [k for k in keep if not cl["items"][k]["pass"]]
                ok = cl["items"][item]["pass"] and not reg
                results.append({"name": name, "n": n, "ckpt": f, "label": label, "cl": cl, "reg": reg})
                self.log(f"`{label}`: {self.brief(cl)}" + (f" — regressed: {', '.join(reg)}" if reg else "") +
                         (" — **passes the stage**" if ok else ""))
                if ok and (winner is None or cl["items"][item]["margin"] > winner["cl"]["items"][item]["margin"]):
                    winner = results[-1]
            if winner is not None:
                break
            alive = [r for r in runs.values() if r["p"].poll() is None]
            if not alive and not futs:
                missed = False                              # a final checkpoint written just before exit
                for name, r in runs.items():
                    d = self.run_dir(r["tag"])
                    for f in glob.glob(os.path.join(d, "model_*.pt")) if d else []:
                        n = int(re.search(r"model_(\d+)\.pt$", f).group(1))
                        if n and n % 100 == 0 and n not in r["seen"]:
                            missed = True
                if not missed:
                    break
            time.sleep(30)
        for r in runs.values():
            self.stop(r["p"])
        if winner is None:
            cands = [x for x in results if not x["reg"]]
            best = max(cands, key=lambda x: x["cl"]["items"][item]["margin"], default=None)
            if best and best["cl"]["items"][item]["margin"] > base_cl["items"][item]["margin"] + 1e-6:
                winner = best
                self.log(f"no checkpoint passes `{item}`; best improvement without regressions: `{best['label']}` "
                         f"({base_cl['items'][item]['margin']:+.2f} -> {best['cl']['items'][item]['margin']:+.2f})")
            else:
                self.log(f"no checkpoint improves `{item}` without regressions: start kept")
                return
        self.accept(winner, item, runs[winner["name"]]["knobs"])

    def accept(self, w, item, knobs):
        n = len(self.state["accepted"]) + 1
        dst = os.path.join(self.L, "accepted", f"{n:02d}_{item}_{w['name']}_{w['n']}")
        src = os.path.join(self.L, "evals", w["cl"]["id"])
        if os.path.exists(dst):
            shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("bt", "bt_blend"))
        shutil.copy(w["ckpt"], os.path.join(dst, "model.pt"))
        self.state["warm"] = os.path.join(dst, "model.pt")
        self.state["warm_label"] = w["label"]
        self.state["knobs"].update(knobs)
        self.state["accepted"].append({"n": n, "item": item, "label": w["label"], "dir": dst, "knobs": knobs,
                                       "items": {k: v["pass"] for k, v in w["cl"]["items"].items()}})
        self.save()
        self.log(f"**accepted** `{w['label']}` for `{item}` -> {dst}; knobs now: "
                 f"{' '.join(f'{k}={v}' for k, v in self.state['knobs'].items())}")

    # ---------- the loop ----------
    def run(self):
        if self.a.time:
            item, variants = STAGES[0]
            ps = [self.start(f"time_{name}", knobs, 30, self.state["warm"]) for name, knobs in variants[: self.a.parallel]]
            for p in ps:
                p.wait()
            for name, _ in variants[: self.a.parallel]:
                lg = open(os.path.join(self.L, f"train_time_{name}.log")).read()
                ts = [float(x) for x in re.findall(r"Iteration time:\s*([\d.]+)", lg)]
                self.log(f"time run `{name}`: {len(ts)} iterations, median {sorted(ts)[len(ts) // 2] if ts else float('nan'):.2f} s")
            return
        while self.state["cycle"] < self.a.cycles:
            while self.state["stage"] < len(STAGES):
                self.stage(self.state["stage"])
                self.state["stage"] += 1
                self.save()
            cl = self.evaluate(self.state["warm"], self.state["warm_label"])
            self.log(f"**end of cycle {self.state['cycle']}**: `{self.state['warm_label']}` {self.brief(cl)}")
            if cl["all_pass"]:
                self.log("**all 6 items pass**: loop finished")
                return
            self.state["cycle"] += 1; self.state["stage"] = 0
            self.save()
        self.log("cycles used up; best so far: " + self.state["warm_label"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--bt", help="realism_backtest folder (default WORK/xt/realism_backtest)")
    ap.add_argument("--template", help="pc-b's trot policy.pt (default WORK/builds/trot_payload_299.pt)")
    ap.add_argument("--r51", help="the r51 build (default WORK/builds/r51.pt)")
    ap.add_argument("--deploy", help="deploy.yaml (default WORK/builds/deploy.yaml)")
    ap.add_argument("--parallel", type=int, default=5); ap.add_argument("--envs", type=int, default=2048)
    ap.add_argument("--stage-iters", type=int, default=400); ap.add_argument("--cycles", type=int, default=2)
    ap.add_argument("--eval-par", type=int, default=2); ap.add_argument("--eval-workers", type=int, default=6)
    ap.add_argument("--knee-bar", type=float, default=0.10); ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--blend", default="up1=3.3,dn1=3.0,up2=6.0,dn2=5.5,fade=0.4,ramp=1.0,hold=3.5")
    ap.add_argument("--time", action="store_true")
    a = ap.parse_args()
    W = os.path.abspath(a.work)
    a.bt = a.bt or os.path.join(W, "xt", "realism_backtest")
    a.template = a.template or os.path.join(W, "builds", "trot_payload_299.pt")
    a.r51 = a.r51 or os.path.join(W, "builds", "r51.pt")
    a.deploy = a.deploy or os.path.join(W, "builds", "deploy.yaml")
    a.blend_cfg = {k: float(v) for k, v in (kv.split("=") for kv in a.blend.split(","))}
    Loop(a).run()


if __name__ == "__main__":
    main()
