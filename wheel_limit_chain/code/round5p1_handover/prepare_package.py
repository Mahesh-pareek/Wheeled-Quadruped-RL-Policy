"""prepare_package.py <out_dir>: lay out the round 5.1 training package the scripts expect, from this repository.

  code/gallop, code/stride   the version 7 training trees (wheel_limit_chain/tools/build_tree.py, every file checked)
  warm/r41_<net>.pt          round 4.1's checkpoints (wheel_limit_chain/stages/<network>/3_round4p1_self_collision_x1p5/)
  handover_nets/<name>.pt    the frozen neighbours: version 7's final_policy/nets under the names handover.py uses
  handover/, scripts/        this folder
Then, on a CUDA machine with requirements.txt installed: WORK=<dir> bash scripts/run_round5p1.sh <gallop|gallop_lo|robust|sprint> full"""
import pathlib, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent; CHAIN = HERE.parent.parent; REPO = CHAIN.parent
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for tree, name in (("gallop_training", "gallop"), ("stride_training", "stride")):
    subprocess.run([sys.executable, str(CHAIN / "tools" / "build_tree.py"), tree, str(out / "code" / name)], check=True)
ST = CHAIN / "stages"
WARM = {"gallop": "gallop_3_to_6p5_ms", "gallop_lo": "gallop_recovery_4p75_to_5p5_ms", "robust": "stride_robust_above_7_ms", "sprint": "stride_sprint_above_7p5_ms"}
(out / "warm").mkdir(exist_ok=True)
for net, folder in WARM.items():
    ck = next((ST / folder / "3_round4p1_self_collision_x1p5").glob("model_*.pt"))
    shutil.copy(ck, out / "warm" / f"r41_{net}.pt")
NB = {"gallop": "gallop_3_to_6p5_ms", "gallop_lo": "gallop_recovery_4p75_to_5p5_ms", "slow_calm": "slow_rolling_below_3_ms",
      "stride_robust": "stride_robust_above_7_ms", "stride_sprint": "stride_sprint_above_7p5_ms", "stride_recovery": "stride_recovery"}
(out / "handover_nets").mkdir(exist_ok=True)
for old, new in NB.items():
    shutil.copy(REPO / "final_policy" / "nets" / f"{new}.pt", out / "handover_nets" / f"{old}.pt")
(out / "handover").mkdir(exist_ok=True)
for f in ("handover.py", "sitecustomize.py"):
    shutil.copy(HERE / f, out / "handover" / f)
shutil.copytree(HERE / "scripts", out / "scripts", dirs_exist_ok=True)
shutil.copy(HERE / "requirements.txt", out / "requirements.txt")
print("package ready:", out)
