"""Build the three training trees the stability arms run in, on the Mac (git apply needs no repository; the cluster
has no git). Each tree is exactly the code its #37 network last trained with, plus iterations/stability/.

    python3 scripts/stability/build_trees.py <out_dir> [--main <checkout of main>]

  <out>/gallop   repo root code + gallop_chain/stages/13_*/code.patch + sideways tracking (side_track.py + patch):
                 the code of gallop stage 13 (gallop_chain/README.md, "Rebuilding a chain stage")
  <out>/slow     outer_policy_training/slow_net/05_* tree (rebuild_tree.sh's logic, checked against TREE.sha256)
                 + sideways tracking: the code of slow_net_sideways/07 (its STAGE.md)
  <out>/stride   main + the outer_policy_training/stride_v3 overlay (copies restored) + gallop_sprint/code.patch:
                 the code of gallop_sprint stage 02 and of the robust net's Stride trainer
Every tree also gets iterations/stability/ and scripts/stability/. Nothing in the repo is changed.
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def copies():
    out = {}
    for line in (REPO / "COPIES.tsv").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        s, copy, kept = line.split("\t")
        out[copy] = (s, kept)
    return out


def at(path, cp):
    """A repo path, or the kept file it is a stored copy of."""
    p = REPO / path
    if p.is_file():
        return p
    if path in cp:
        return REPO / cp[path][1]
    return None


def apply(tree, patch, directory=None):
    cmd = ["git", "apply", "--unsafe-paths"]
    if directory:
        cmd.append(f"--directory={directory}")
    cmd.append(str(patch))
    subprocess.run(cmd, cwd=tree, check=True)


def add_stability(tree):
    for sub in ("iterations/stability", "scripts/stability"):
        shutil.copytree(REPO / sub, tree / sub, ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)


def entry_override(path, old, new):
    """The drivers call their entry script directly; make it overridable (default unchanged)."""
    t = path.read_text()
    assert old in t, f"{path}: {old!r} not found"
    path.write_text(t.replace(old, new, 1))


def side_track(tree):
    shutil.copy(REPO / "gallop_chain/sideways_retrain/side_track.py", tree / "iterations/side_track.py")
    hc = tree / "iterations/hard_conditions.py"
    t = hc.read_text()
    hook = ("    from iterations import side_track   # sideways tracking + hip tuck for the lineage retrain (XTY_* knobs)\n"
            "    side_track.apply(cfg, play)\n")
    if "side_track.apply" not in t:
        anchor = "def apply(cfg, play: bool = False):\n"
        assert anchor in t, f"{hc}: no apply()"
        hc.write_text(t.replace(anchor, anchor + hook, 1))


def gallop(out):
    tree = out / "gallop"
    if tree.exists():
        sys.exit(f"{tree} exists; build into a new folder (nothing is deleted)")
    for sub in ("iterations", "scripts", "xterra_loco", "gallop_chain/legs_only_trainer"):
        shutil.copytree(REPO / sub, tree / sub, ignore=shutil.ignore_patterns("__pycache__", "*.pt"))
    for f in ("pyproject.toml", "requirements.txt"):
        shutil.copy(REPO / f, tree / f)
    apply(tree, REPO / "gallop_chain/stages/13_pushes_1p6_exported_gallop/code.patch")
    side_track(tree)
    add_stability(tree)
    return tree


def slow(out):
    tree = out / "slow"
    if tree.exists():
        sys.exit(f"{tree} exists; build into a new folder (nothing is deleted)")
    cp = copies()
    root = REPO / "outer_policy_training"
    d = root / "slow_net/05_pushes_1p6_exported_slow_calm"
    bad = 0
    lines = (d / "TREE.sha256").read_text().splitlines()
    for line in lines:
        s, f = line.split(None, 1)
        f = f.lstrip("*")
        src = at(str((d / "code_overrides" / f).relative_to(REPO)), cp) or at(str((root / f).relative_to(REPO)), cp)
        if src is None:
            sys.exit(f"slow tree: missing {f}")
        dst = tree / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dst)
        if sha(dst) != s:
            bad += 1
            print(f"FAILED {f}")
    if bad:
        sys.exit(f"slow tree: {bad} files do not match TREE.sha256")
    print(f"slow tree: {len(lines)} files, all match TREE.sha256")
    side_track(tree)
    entry_override(tree / "scripts/chain/chain_stage.sh", "env $KN python -u iterations/train.py ",
                   "env $KN python -u ${XT_PY_ENTRY:-iterations/train.py} ")
    add_stability(tree)
    return tree


def recipes(tree):
    """gate_stage.sh reads warm/<recipe>_experiment.json; the repo keeps the same settings elsewhere:
    sprint = the exact knob line in gallop_sprint/02_*/STAGE.md, robust = lineage/terrain_training/experiment.json."""
    import json
    import re
    warm = tree / "warm"
    warm.mkdir(exist_ok=True)
    stage = (REPO / "outer_policy_training/gallop_sprint/02_sprint_longer_calf_free_exported_stride_sprint/STAGE.md").read_text()
    line = re.search(r"\*\*Exact knobs\*\*.*?```\n(.*?)\n```", stage, re.S).group(1).split()
    kv = dict(x.split("=", 1) for x in line)
    (warm / "sprint_experiment.json").write_text(json.dumps({"campaign_variables": kv}, indent=2) + "\n")
    rob = json.loads((REPO / "outer_policy_training/stride_v3/lineage/terrain_training/experiment.json").read_text())
    (warm / "robust_experiment.json").write_text(json.dumps({"campaign_variables": rob["campaign_variables"]}, indent=2) + "\n")


def stride(out, main):
    tree = out / "stride"
    if tree.exists():
        sys.exit(f"{tree} exists; build into a new folder (nothing is deleted)")
    shutil.copytree(main, tree, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pdf"))
    cp = copies()
    ov = REPO / "outer_policy_training/stride_v3"
    n = 0
    for p in ov.rglob("*"):
        if p.is_file() and "__pycache__" not in p.parts:
            dst = tree / p.relative_to(ov)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(p, dst)
            n += 1
    prefix = "outer_policy_training/stride_v3/"
    for copy, (s, kept) in cp.items():
        if copy.startswith(prefix):
            dst = tree / copy[len(prefix):]
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / kept, dst)
            assert sha(dst) == s, copy
            n += 1
    bt = REPO / "outer_policy_training/backtester"     # stride_v3/README.md: the overlay needs the backtester package
    shutil.copytree(bt, tree / "backtester", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    apply(tree, REPO / "outer_policy_training/gallop_sprint/code.patch")
    recipes(tree)
    entry_override(tree / "gate_stage.sh", "env $KN python -u scripts/stride_control/train.py ",
                   "env $KN python -u ${STAB_WRAP:-} scripts/stride_control/train.py ")
    print(f"stride tree: main + {n} overlay files + gallop_sprint/code.patch")
    add_stability(tree)
    return tree


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--main", help="a checkout of the repository's main branch (for the Stride tree)")
    ap.add_argument("--only", nargs="*", default=["gallop", "slow", "stride"])
    a = ap.parse_args()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if "gallop" in a.only:
        print("gallop tree:", gallop(out))
    if "slow" in a.only:
        print("slow tree:", slow(out))
    if "stride" in a.only:
        if not a.main:
            sys.exit("--main is needed for the Stride tree")
        print("stride tree:", stride(out, Path(a.main).resolve()))
