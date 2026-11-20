"""Replay PR #14's whole training chain for one variant (K, RMA, IDH or BOTH).

    python scripts/stride_rmaid/chain.py --variant RMA                 # full run (GPU)
    python scripts/stride_rmaid/chain.py --variant RMA --smoke          # 2 iterations per stage, CPU
    python scripts/stride_rmaid/chain.py --variant RMA --status

Steps come from chain.json (24 steps: 18 of PR #14's stages and conversions,
4 RMA phase-2 steps, the final composition, the evaluation). Each step records
its result in analysis/rmaid/<variant>/state.json; re-running continues after
the last finished step (a half-finished training stage restarts from its warm
start). All outputs live under the repository root, as PR #14's tools require.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "stride_control"))
sys.path.insert(0, str(ROOT / "scripts" / "stride_rmaid"))

TASK = "xTerra-StrideControl-Dhav1w-v1"
RUNS = ROOT / "logs" / "him_rsl_rl" / "mjlab" / "stride_control"


class Chain:
    def __init__(self, args):
        self.args = args
        self.variant = args.variant
        self.out = ROOT / "analysis" / "rmaid" / (self.variant + ("_smoke" if args.smoke else ""))
        self.out.mkdir(parents=True, exist_ok=True)
        self.state_path = self.out / "state.json"
        self.state = json.loads(self.state_path.read_text()) if self.state_path.exists() else {}
        self.spec = json.loads((ROOT / "scripts" / "stride_rmaid" / "chain.json").read_text())
        self.log = self.out / "chain.log"

    # ---- bookkeeping ---------------------------------------------------------
    def say(self, text):
        line = f"[{time.strftime('%H:%M:%S')}] [{self.variant}] {text}"
        print(line, flush=True)
        with open(self.log, "a") as stream:
            stream.write(line + "\n")

    def save(self):
        temporary = self.state_path.with_suffix(".pending")
        temporary.write_text(json.dumps(self.state, indent=1) + "\n")
        os.replace(temporary, self.state_path)

    def rel(self, path):
        return str(Path(path).resolve().relative_to(ROOT))

    def env(self, extra=None):
        env = dict(os.environ)
        for key in [k for k in env if k.startswith("STRIDE_")]:
            env.pop(key)
        env["XT_RMA_PHASE"] = "policy"
        env.update(extra or {})
        env["XT_VARIANT"] = self.variant
        env["PYTHONPATH"] = os.pathsep.join([str(ROOT), env.get("PYTHONPATH", "")])
        env.setdefault("MUJOCO_GL", "egl")
        return env

    def run(self, cmd, env=None, log=None):
        log = log or self.log
        with open(log, "a") as stream:
            stream.write("$ " + " ".join(map(str, cmd)) + "\n")
            stream.flush()
            subprocess.run([str(c) for c in cmd], check=True, cwd=ROOT, env=env or self.env(),
                           stdout=stream, stderr=subprocess.STDOUT)

    def warm_path(self, step_id):
        return ROOT / self.state[step_id]["warm"]

    # ---- step kinds --------------------------------------------------------------
    def do_export(self, step):
        from export import export
        destination = self.out / step["id"] / "package"
        if destination.exists():
            import shutil
            shutil.rmtree(destination)
        export(ROOT / step["source"], ROOT / step["params"], destination, symmetry=0.5,
               gain=step.get("gain", 0.0), tau_i=step["tau_i"], turn_gain=step.get("turn_gain"),
               yaw_rate_blend=step.get("yaw_rate_blend", 0.0))
        return dict(package=self.rel(destination), warm=self.rel(destination / "final_weights.pt"))

    def _train(self, step, run_name, warm, iterations, extra_env=None):
        env = self.env({**step["env"], **(extra_env or {})})
        env["STRIDE_SIM_DT"] = str(step["sim_dt"])
        env["STRIDE_DECIMATION"] = str(step["decimation"])
        iterations = 2 if self.args.smoke else iterations
        envs = 16 if self.args.smoke else step["envs"]
        if self.args.smoke:
            env["STRIDE_SAVE_INTERVAL"] = "1"
            env.setdefault("XT_IDH_CALIB_ITERS", "1")
        before = set(RUNS.glob(f"*_{run_name}")) if RUNS.exists() else set()
        self.run([sys.executable, "-u", "iterations/stride_rmaid/train.py", "--snapshot", step["snapshot"],
                  "--task", TASK, "--warm_start", warm, "--num_envs", envs, "--max_iterations", iterations,
                  "--run_name", run_name, "--sim_dt", step["sim_dt"], "--decimation", step["decimation"],
                  "--headless", "--logger", "tensorboard", "--device", self.args.device],
                 env=env, log=self.out / f"{step['id']}_train.log")
        runs = sorted(set(RUNS.glob(f"*_{run_name}")) - before)
        if len(runs) != 1:
            raise RuntimeError(f"Expected one new run for {run_name}, found {runs}")
        return runs[0], env

    def _export_all(self, run, step, env, destination):
        from export import export
        packages = []
        tau = float(env.get("STRIDE_HEADING_TAU", "4.0"))
        yaw = float(env.get("STRIDE_YAW_RATE", "0.0"))
        import select_stage
        for checkpoint in sorted(run.glob("model_*.pt"), key=lambda p: select_stage._order(p.stem)):
            name = checkpoint.stem
            if name == "model_initial" or name.split("_")[-1].isdigit():
                target = destination / name
                if not target.exists():
                    export(checkpoint, run / "params", target, symmetry=0.5, tau_i=tau, yaw_rate_blend=yaw)
                packages.append(target)
        return packages

    def do_train(self, step):
        import select_stage
        run_name = f"rmaid_{self.variant}{'_smoke' if self.args.smoke else ''}_{step['id']}"
        warm = self.warm_path(step["warm"])
        run, env = self._train(step, run_name, self.rel(warm), step["iterations"])
        packages = self._export_all(run, step, env, self.out / step["id"] / "packages")
        select = step["select"]
        names = [p.name for p in packages]
        if self.args.smoke and select["mode"] in ("triage", "control"):
            candidates = packages[-1:]
        else:
            candidates = packages
        results = select_stage.triage(select["mode"], candidates, self.out / step["id"] / "triage",
                                      self.args.workers, select.get("commands"), self.args.smoke,
                                      log=self.out / f"{step['id']}_triage.log")
        pick, how = select_stage.choose(results, select["pr14_pick"], names)
        package = self.out / step["id"] / "packages" / pick
        self.say(f"{step['id']} picked {pick} ({how['rule']}); scores "
                 + ", ".join(f"{k} {v['score']:.3f}{'' if v['valid'] else ' (fail)'}" for k, v in sorted(results.items())))
        return dict(run=self.rel(run), pick=pick, selection=how, results=results,
                    checkpoint=self.rel(run / f"{pick}.pt"), params=self.rel(run / "params"),
                    package=self.rel(package), warm=self.rel(package / "final_weights.pt"),
                    env={k: v for k, v in env.items() if k.startswith(("STRIDE_", "XT_"))})

    def do_fold_scale(self, step):
        """PR #14's 'adapted' warm start: fold fixed output factors into the sprint actor."""
        import torch
        from export_mixture import expert_spec
        from fold_adapter import fold
        spec, _ = expert_spec(ROOT / self.state[step["source"]]["package"])
        _, folded = fold(dict(expert=spec, adapter=dict(step["adapter"])))
        destination = self.out / step["id"]
        destination.mkdir(parents=True, exist_ok=True)
        torch.save(folded["weights"], destination / "final_weights.pt")
        return dict(warm=self.rel(destination / "final_weights.pt"), adapter=step["adapter"])

    def _driver_package(self, source_step, name, gain, tau, yaw):
        """Re-package a selected driver checkpoint with composition settings (e.g. control gain 8)."""
        from export import export
        destination = self.out / "slots" / name
        if not destination.exists():
            info = self.state[source_step]
            export(ROOT / info["checkpoint"], ROOT / info["params"], destination, symmetry=0.5,
                   gain=gain, tau_i=tau, yaw_rate_blend=yaw)
        return destination

    def do_adapter_search(self, step):
        import torch
        from compose import compose
        from fold_adapter import fold
        work = self.out / step["id"]
        v2 = work / "v2_package"
        if not v2.exists():
            slots = dict(control=self._driver_package(step["control"], f"{step['id']}_control", 8.0, 4.0, 1.0),
                         robust=ROOT / self.state[step["robust"]]["package"],
                         sprint=ROOT / self.state[step["sprint"]]["package"])
            compose(ROOT / step["composition"], slots, v2)
        bundle = torch.load(ROOT / step["composition"] / "final_weights.pt", map_location="cpu", weights_only=False)
        # PR #14 did not record the search's starting adapter. Start from the v2 composition's
        # adapter, clamped into search_adapter.py's bounds (its command gain 1.0 is below the
        # 1.05 lower bound); the clamped start is recorded in the result.
        import numpy as np
        import search_adapter
        start = search_adapter.vector({"adapter": bundle["sprint"]["adapter"]})
        clamped = np.clip(start, search_adapter.LOW, search_adapter.HIGH)
        initial = work / "initial.json"
        initial.write_text(json.dumps(search_adapter.config(clamped)) + "\n")
        search = work / "search"
        generations = 1 if self.args.smoke else step["generations"]
        population = 8 if self.args.smoke else step["population"]
        if not (search / "best_package" / "final_weights.pt").exists():
            if search.exists():
                import shutil
                shutil.rmtree(search)
            self.run([sys.executable, "scripts/stride_control/search_adapter.py", "--source", self.rel(v2),
                      "--initial", self.rel(initial), "--out", self.rel(search), "--generations", generations,
                      "--population", population, "--seed", step["seed"], "--workers", self.args.workers],
                     log=self.out / f"{step['id']}_search.log")
        best = torch.load(search / "best_package" / "final_weights.pt", map_location="cpu", weights_only=False)
        _, folded = fold(best["sprint"])
        torch.save(folded["weights"], work / "final_weights.pt")
        best_json = json.loads((search / "best.json").read_text())
        self.say(f"{step['id']} best adapter score {best_json['score']:.3f} (valid {best_json['valid']})")
        return dict(warm=self.rel(work / "final_weights.pt"), adapter=best_json["config"]["adapter"],
                    search_start=json.loads(initial.read_text()),
                    score=best_json["score"], valid=best_json["valid"])

    def do_rma_adapt(self, step):
        if self.variant not in ("RMA", "BOTH"):
            return dict(skipped="variant has no RMA")
        stage = next(s for s in self.spec["steps"] if s["id"] == step["stage"])
        info = self.state[step["stage"]]
        run_name = f"rmaid_{self.variant}{'_smoke' if self.args.smoke else ''}_{step['id']}"
        run, env = self._train(stage, run_name, info["warm"], step["iterations"], {"XT_RMA_PHASE": "adapt"})
        last = max(run.glob("model_*.pt"), key=lambda p: -1 if p.stem.endswith("initial") else int(p.stem.split("_")[-1]))
        packages = self._export_all(run, stage, env, self.out / step["id"] / "packages")
        package = next(p for p in packages if p.name == last.stem)
        log = json.loads((run / "adaptation_log.json").read_text())
        self.say(f"{step['id']} phase 2 done: final phi MSE {log[-1]['adapt_mse']:.4g}")
        return dict(run=self.rel(run), checkpoint=self.rel(last), params=self.rel(run / "params"),
                    package=self.rel(package), warm=self.rel(package / "final_weights.pt"), final_mse=log[-1]["adapt_mse"])

    def do_compose(self, step):
        from compose import compose
        slots = {}
        for slot in ("control", "robust", "sprint", "recovery"):
            cfg = step[slot]
            adapt, stage = cfg["step"].split("|")
            source = adapt if adapt in self.state and "skipped" not in self.state[adapt] else stage
            slots[slot] = self._driver_package(source, f"F_{slot}", cfg.get("gain", 0.0), cfg["tau_i"],
                                               cfg["yaw_rate_blend"])
        destination = self.out / "final"
        if destination.exists():
            import shutil
            shutil.rmtree(destination)
        policy = compose(ROOT / step["base"], slots, destination)
        self.say(f"composition written: {self.rel(policy)}")
        return dict(policy=self.rel(policy), slots={k: self.rel(v) for k, v in slots.items()})

    def _team_spec(self, policy, evaluation):
        spec = evaluation / "team_policy.json"
        spec.write_text(json.dumps({self.variant: self.rel(policy)}) + "\n")
        return spec

    def do_evaluate(self, step):
        policy = ROOT / self.state[step["policy"]]["policy"]
        evaluation = self.out / "evaluation"
        evaluation.mkdir(exist_ok=True)
        bench = "iterations/stride_control/benchmarks/v3"
        commands = {
            "fine": [sys.executable, "scripts/stride_control/speed_campaign.py", "--policies", self.rel(policy),
                     "--jobs", f"{bench}/fine_jobs.json", "--out", self.rel(evaluation / "fine"), "--workers", self.args.workers],
            "team": [sys.executable, "scripts/stride_control/qualify_team.py", "--policy-spec",
                     self.rel(self._team_spec(policy, evaluation)), "--out", self.rel(evaluation / "team"),
                     "--seeds", "43701", "43703", "43711", "--commands", "7.5", "8.0", "8.5"],
            "terrain": [sys.executable, "-m", "backtester", "--policy", self.rel(policy), "--suite",
                        f"{bench}/terrain_suite.json", "--seed", "43801", "--out", self.rel(evaluation / "terrain")],
            "surfaces": [sys.executable, "-m", "backtester", "--policy", self.rel(policy), "--suite",
                         f"{bench}/surface_suite.json", "--seed", "43811", "--out", self.rel(evaluation / "surfaces")],
        }
        if self.args.smoke:
            commands = {"smoke_dash": [sys.executable, "scripts/stride_control/speed_campaign.py", "--policies",
                                       self.rel(policy), "--commands", "8.5", "--out",
                                       self.rel(evaluation / "smoke_dash"), "--workers", "1"]}
        done = {}
        for name, cmd in commands.items():
            if (evaluation / name).exists():
                done[name] = "already present"
                continue
            try:
                self.run(cmd, log=self.out / f"E_{name}.log")
                done[name] = "ok"
            except subprocess.CalledProcessError as error:
                done[name] = f"failed ({error.returncode}); see E_{name}.log"
            self.say(f"evaluation {name}: {done[name]}")
        return dict(results=done, folder=self.rel(evaluation))

    # ---- driver ------------------------------------------------------------------
    def main(self):
        if self.args.status:
            for step in self.spec["steps"]:
                info = self.state.get(step["id"])
                print(f"{step['id']:10s} {step['kind']:15s} {'done' if info else '-':5s} "
                      f"{(info or {}).get('pick', (info or {}).get('skipped', ''))}")
            return
        only = set(self.args.only or [])
        for step in self.spec["steps"]:
            if only and step["id"] not in only:
                continue
            if step["id"] in self.state and not self.args.redo:
                continue
            self.say(f"step {step['id']} ({step['kind']}, PR #14: {step.get('pr14', '-')})")
            started = time.time()
            result = getattr(self, f"do_{step['kind']}")(step)
            result["seconds"] = round(time.time() - started, 1)
            self.state[step["id"]] = result
            self.save()
        self.say("chain complete")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", required=True, choices=["K", "RMA", "IDH", "BOTH"])
    parser.add_argument("--smoke", action="store_true", help="2 iterations, 16 envs, short triage (CPU check)")
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--redo", action="store_true")
    parser.add_argument("--status", action="store_true")
    Chain(parser.parse_args()).main()


if __name__ == "__main__":
    main()
