"""assemble.py: export the fine-tuned nets with each net's own recipe (all checked to reproduce the shipped nets exactly from their
parent checkpoints) and build the speed-bands tree with the 35 rad/s wheel limit.

  python tools/assemble.py <out_dir> [--gallop CKPT] [--gallop_lo CKPT] [--calm CKPT] [--shove CKPT] [--robust CKPT] [--sprint CKPT]
Nets not given keep version 6's. Writes <out_dir>/final.pt (Pi-optimised), final_plain.pt, deploy.yaml.
This submission was built with --clip 33 --vnl 45: wheel targets clipped to +-33 rad/s, motor no-load speed kept at 45 rad/s
(the defaults, 34 and 45, are not what was submitted),
and nets/ (the exported networks).

A record of the export: it does not run as is. It also needs the export params/ and repo/ (a copy of the policy tree)
in wheel_limit_chain/, which are not in this repository."""
import argparse, os, shutil, subprocess, sys
from pathlib import Path

A = Path(__file__).resolve().parent.parent   # wheel_limit_chain/
T = A / "work" / "trees"   # training trees rebuilt by build_tree.py (see main)
GAL, STR = T / "gallop_training", T / "stride_training"
PY = sys.executable


def run(cmd, cwd):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONPATH=str(cwd))
    r = subprocess.run([PY, *map(str, cmd)], cwd=cwd, env=env, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"FAILED {cmd}\n{r.stdout[-800:]}\n{r.stderr[-1500:]}")
    return r.stdout


def hip_clamp(src, dst):
    run([A.parent / "final_policy/hip_clamp.py", src, dst, 25], GAL)


def export_gallop(ckpt, params, name, out, w):
    sub = GAL / "submissions/final" / name
    shutil.rmtree(sub, ignore_errors=True)
    run(["iterations/it10_heading/make_submission.py", ckpt, params, name, "--sym", 0, "--vx", 8.5], GAL)
    hc, eu = w / f"{name}_hc", w / f"{name}_eu"
    for d in (hc, eu): shutil.rmtree(d, ignore_errors=True)
    hip_clamp(sub, hc)
    run([A.parent / "final_policy/euler_gallop.py", hc, eu, 1.0, 1.5], GAL)
    run(["iterations/it10_heading/strip_debug.py", eu / "policy.pt", out], GAL)


def export_slow(ckpt, params, name, out, w):
    sub = GAL / "submissions/final" / name
    shutil.rmtree(sub, ignore_errors=True)
    run(["iterations/it10_heading/make_submission.py", ckpt, params, name, "--add_gI", 12, "--vx", 7.0], GAL)
    hc = w / f"{name}_hc"; shutil.rmtree(hc, ignore_errors=True)
    hip_clamp(sub, hc)
    run(["iterations/it10_heading/strip_debug.py", hc / "policy.pt", out], GAL)


def export_stride(ckpt, params, name, sym, out, w):
    ex, hc = w / f"{name}_ex", w / f"{name}_hc"
    for d in (ex, hc): shutil.rmtree(d, ignore_errors=True)
    run(["scripts/stride_control/export.py", ckpt, params, ex, "--symmetry", sym, "--tau-i", 20, "--yaw-rate-blend", 1.0], STR)
    hip_clamp(ex, hc)
    shutil.copy(hc / "policy.pt", out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--clip", default="34"); ap.add_argument("--vnl", default="45")
    for n in ("gallop", "gallop_lo", "calm", "shove", "robust", "sprint"): ap.add_argument(f"--{n}")
    a = ap.parse_args()
    for tree in ("gallop_training", "stride_training"):
        subprocess.run([PY, str(A / "tools" / "build_tree.py"), tree, str(T / tree)], check=True)
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True); nets = out / "nets"; nets.mkdir(exist_ok=True)
    w = out / "work"; w.mkdir(exist_ok=True)
    jobs = {"gallop": ("gallop_3_to_6p5_ms", lambda c, o: export_gallop(c, A / "params/gallop", "gallop", o, w)),
            "gallop_lo": ("gallop_recovery_4p75_to_5p5_ms", lambda c, o: export_gallop(c, A / "params/gallop_lo", "gallop_lo", o, w)),
            "calm": ("slow_rolling_below_3_ms", lambda c, o: export_slow(c, A / "params/slow_calm", "slow", o, w)),
            "shove": ("slow_shove_recovery_below_3_ms", lambda c, o: export_slow(c, A / "params/slow_shove", "shove", o, w)),
            "robust": ("stride_robust_above_7_ms", lambda c, o: export_stride(c, A / "params/robust", "robust", 0, o, w)),
            "sprint": ("stride_sprint_above_7p5_ms", lambda c, o: export_stride(c, A / "params/sprint", "sprint", 0.5, o, w))}
    repl = []
    for k, (net, fn) in jobs.items():
        ck = getattr(a, k)
        if ck:
            dst = nets / f"{net}.pt"; fn(Path(ck).resolve(), dst); repl += ["--net", f"{net}={dst}"]; print("exported", net, "<-", ck, flush=True)
    repo = out / "repo"; shutil.rmtree(repo, ignore_errors=True)
    shutil.copytree(A / "repo", repo)
    run([A / "tools" / "set_wheel_clip.py", repo, "--clip", a.clip, "--vnl", a.vnl], A)
    print(run([repo / "policy/build.py", out / "build", *repl], repo).strip()[-600:], flush=True)
    shutil.copy(out / "build/final.pt", out / "final_plain.pt")
    run([repo / "policy/optimize_pi.py", out / "final_plain.pt", out / "final.pt"], repo)
    shutil.copy(repo / "submission/deploy.yaml", out / "deploy.yaml")
    print(run([repo / "final_policy/eqcheck.py", out / "final_plain.pt", out / "final.pt"], repo).strip()[-300:])
    print("done ->", out / "final.pt")


main()
