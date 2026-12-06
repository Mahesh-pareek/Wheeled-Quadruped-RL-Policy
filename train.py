#!/usr/bin/env python3
"""Train the speed-bands policy from scratch and build submission/final.pt.

Runs every stage of every network in training_manifest.yaml in order (each stage warm-starts from the previous
stage's real output), exports the networks with the recipes of final_policy/README.md and builds final.pt with
final_policy/build.py. TRAINING.md describes the order, the gaps and what each mode checks.

    python train.py                          # everything (needs CUDA and the training dependencies)
    python train.py --list                   # stages, status and warm starts
    python -I train.py --dry-run             # check everything without training (no GPU)
    python train.py --only gallop --from gallop/10_physics_2p5ms --to gallop/13_pushes_1p6_exported_gallop
    python train.py --use-stored-checkpoints # exports + build only, from the stored checkpoints

Every stage writes to <out>/<network>/<stage>/ (tree/ = its code tree, console.log, output.pt, step.json), never into
the repository's stored folders. A stage whose output.pt exists is skipped (rerun with --force); an interrupted stage
reruns in its existing tree, where the chain scripts resume their own run.
"""
import argparse
import glob
import hashlib
import json
import os
import pickletools
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent
MANIFEST = REPO / "training_manifest.yaml"
# environment variables the training scripts read as knobs; cleared so a shell's leftovers cannot leak into a stage
KNOB_ENV = re.compile(r"^(STRIDE_|GATE_|XT|LEGS_|SG_|CHAIN_|WC_|BANK_|HARD$|GALLOP$|MOTOR$|EXTRA_KNOBS$|CLEAR_KNOBS$|"
                      r"HARD_KNOBS$|GALLOP_KNOBS$|TILT_KNOBS$|MOTOR_KNOBS$|CALF_KNOBS$|STEPS$|HOLD$|BT$|WORK$|RUN$)")
STORED_DIRS = {"gallop_chain", "trot_gallop_chain", "multi_net_policy_training", "wheel_limit_chain", "final_policy",
               "submission", "iterations", "scripts", "xterra_loco", "testers", "logs", "docs", "report", "presentation",
               "drivelab_simulator", "licenses"}
PLACEHOLDER = re.compile(r"\{(envs|device|repo|tree|stage|work|in|result|backtester)\}")


# ------------------------------------------------------------------------------------------------ manifest
class Manifest:
    def __init__(self, path=MANIFEST):
        m = yaml.safe_load(path.read_text())
        self.parts = m["tree_parts"]
        self.recipes = m["recipes"]
        self.networks = m["networks"]
        self.steps = m["steps"]
        self.by_id = {}
        for s in self.steps:
            if s["id"] in self.by_id:
                raise SystemExit(f"duplicate step id {s['id']}")
            self.by_id[s["id"]] = s
            s.setdefault("network", s["id"].split("/")[0])

    def ops(self, ops):
        """Tree ops with every {use: part} expanded."""
        out = []
        for op in ops or []:
            if "use" in op:
                out += self.ops(self.parts[op["use"]])
            else:
                out.append(op)
        return out

    def tree_ops(self, step):
        if step["kind"] == "export":
            return self.ops(self.recipes[step["recipe"]].get("tree"))
        return self.ops(step.get("tree"))

    def refs(self, step):
        """Every step this step reads the output of."""
        r = []
        if step.get("parent") not in (None, "scratch"):
            r.append(step["parent"])
        for v in (step.get("put") or {}).values():
            if v.startswith("step:"):
                r.append(v[5:])
        if step.get("input", "").startswith("step:"):
            r.append(step["input"][5:])
        return list(dict.fromkeys(r))


def stage_dir(out, step):
    return out / step["id"]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fill(text, ctx):
    return PLACEHOLDER.sub(lambda m: str(ctx[m.group(1)]) if m.group(1) in ctx else m.group(0), text)


# ------------------------------------------------------------------------------------------------ knobs
def md_block(rel, after):
    """The code block that follows the bullet "**<after>**" in a STAGE.md, as one line."""
    lines = (REPO / rel).read_text().splitlines()
    i = next((k for k, l in enumerate(lines) if f"**{after}" in l), None)
    if i is None:
        raise ValueError(f"{rel}: no '**{after}'")
    j = next(k for k in range(i + 1, len(lines)) if lines[k].strip().startswith("```"))
    k = next(k for k in range(j + 1, len(lines)) if lines[k].strip().startswith("```"))
    return " ".join(l.strip() for l in lines[j + 1:k] if l.strip())


def log_line(rel, prefix):
    for l in (REPO / rel).read_text(errors="replace").splitlines():
        if l.startswith(prefix):
            return l[len(prefix):].strip()
    raise ValueError(f"{rel}: no line starting with '{prefix}'")


def knob_tokens(line, where):
    toks = shlex.split(line)
    bad = [t for t in toks if "=" not in t or not re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t)]
    if bad or not toks:
        raise ValueError(f"{where}: not a knob line: {bad[:3] or 'empty'}")
    return toks


def step_env(step, ctx):
    """(env additions, knob lines as read) of a training step."""
    env = {k: fill(str(v), ctx) for k, v in (step.get("env") or {}).items()}
    read = []
    for kn in step.get("knobs") or []:
        if "md" in kn:
            line, where = md_block(kn["md"], kn["after"]), f"{kn['md']} ({kn['after']})"
        else:
            line, where = log_line(kn["log"], kn["prefix"]), kn["log"]
        toks = knob_tokens(line, where)
        read.append((where, line))
        if kn["into"] == "env":
            for t in toks:
                k, v = t.split("=", 1)
                env[k] = v
        else:                                  # e.g. EXTRA_KNOBS: chain_stage.sh splits it on "+" or ","
            if any("," in t or "+" in t for t in toks):
                raise ValueError(f"{where}: a value holds ',' or '+', which {kn['into']} cannot carry")
            env[kn["into"]] = "+".join(toks)
    return env, read


def base_env():
    env = {k: v for k, v in os.environ.items() if not KNOB_ENV.match(k)}
    env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env.get("PATH", "")   # "python" = this interpreter
    env["PYTHONUNBUFFERED"] = "1"
    env.pop("PYTHONPATH", None)
    return env


# ------------------------------------------------------------------------------------------------ trees
class TreeError(Exception):
    pass


def run_quiet(cmd, cwd, env=None):
    p = subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return p.returncode, p.stdout


def materialize(ops, dest, log=print):
    """Build a code tree from tree ops. Returns warnings (non-fatal)."""
    dest.mkdir(parents=True, exist_ok=True)
    warn = []
    ign = shutil.ignore_patterns("__pycache__", "*.pyc")
    for op in ops:
        if "copy" in op or "link" in op:
            rel = op.get("copy", op.get("link"))
            src = REPO / rel
            to = dest / op.get("to", rel)
            if not src.exists():
                raise TreeError(f"missing in repository: {rel}")
            to.parent.mkdir(parents=True, exist_ok=True)
            if "link" in op:
                if not to.exists():
                    to.symlink_to(src)
            elif src.is_dir():
                shutil.copytree(src, to, dirs_exist_ok=True, ignore=ign)
            else:
                shutil.copy2(src, to)
        elif "patch" in op:
            env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(dest.parent))   # never apply against an enclosing repo
            rc, out = run_quiet(["git", "apply", "--whitespace=nowarn", str(REPO / op["patch"])], dest, env)
            if rc:
                raise TreeError(f"patch does not apply: {op['patch']}\n{out.strip()}")
        elif "build_tree" in op:
            to = dest / op.get("to", ".")
            rc, out = run_quiet([sys.executable, "-I", str(REPO / "wheel_limit_chain/tools/build_tree.py"), op["build_tree"], str(to)], REPO)
            if rc:
                raise TreeError(f"build_tree {op['build_tree']}: {out.strip()[-500:]}")
        elif "rebuild_tree" in op:
            warn += rebuild_slow_tree(op["rebuild_tree"], dest)
        elif "write" in op:
            p = dest / op["write"]
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(op["text"] + "\n")
        else:
            raise TreeError(f"unknown tree op {op}")
    return warn


def rebuild_slow_tree(name, dest):
    """multi_net_policy_training/slow_net/rebuild_tree.sh in Python (same file lookup, same TREE.sha256 check), so the
    tree builds the same with any shell. Needs the stored-once copies restored (main() does that first). A file that
    cannot be found is an error; a file whose sha256 differs from TREE.sha256 is reported."""
    top, root = REPO, REPO / "multi_net_policy_training"
    d = root / "slow_net" / name
    if not (d / "TREE.sha256").is_file():
        raise TreeError(f"rebuild_tree: unknown model {name}")
    kept = {}
    for line in (REPO / "COPIES.tsv").read_text().splitlines():
        if line and not line.startswith("#"):
            f = line.split("\t")
            kept[f[1]] = f[2]

    def at(p):
        if p.is_file():
            return p
        try:
            k = kept.get(p.relative_to(top).as_posix())
        except ValueError:
            k = None
        return top / k if k and (top / k).is_file() else None

    def stored(f):
        w = "iterations/it10_heading/warm/"
        if f.startswith(w):
            return d / "code_overrides/iterations/it10_heading" / f[len(w):]
        if f == "scripts/chain/chain_stage.sh":
            return d / "chain_stage.sh"
        return d / "code_overrides" / f

    missing, bad = [], []
    for line in (d / "TREE.sha256").read_text().splitlines():
        if not line.strip():
            continue
        digest, f = line.split(None, 1)
        f = f.strip()
        if f in ("iterations/it10_heading/README.md", "iterations/it9_straight/README.md"):
            continue
        src = next((x for x in (at(stored(f)), at(root / f), at(top / f)) if x), None)
        if src is None:
            missing.append(f)
            continue
        dst = dest / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        if sha256(dst) != digest:
            bad.append(f)
    if missing:
        raise TreeError(f"rebuild_tree {name}: not found in the repository: {', '.join(missing[:10])}")
    return [f"rebuild_tree {name}: differs from TREE.sha256: {', '.join(bad)}"] if bad else []


# ------------------------------------------------------------------------------------------------ copies
def listed_copies():
    out = []
    for name, col in (("COPIES.tsv", 1), ("NEAR_COPIES.tsv", 1)):
        for line in (REPO / name).read_text().splitlines():
            if line and not line.startswith("#"):
                f = line.split("\t")
                out.append((f[col], f[0]))
    return out


def restore_copies(log):
    """Restore the copies stored once (scripts/restore_copies.sh); return the ones this call added."""
    missing = [(p, h) for p, h in listed_copies() if not (REPO / p).exists()]
    if missing:
        rc, out = run_quiet(["bash", str(REPO / "scripts/restore_copies.sh")], REPO)
        log(f"[copies] {out.strip().splitlines()[-1] if out.strip() else ''}")
        if rc:
            raise SystemExit(f"scripts/restore_copies.sh failed:\n{out}")
    return missing


def clean_copies(added, log):
    n = 0
    for p, h in added:
        f = REPO / p
        if f.is_file() and sha256(f) == h:
            f.unlink()
            n += 1
    if added:
        log(f"[copies] removed the {n} copies this run restored")


# ------------------------------------------------------------------------------------------------ running
def stream(cmd, cwd, env, logf, echo=True):
    logf.write(f"$ (cd {cwd}) {cmd}\n")
    logf.flush()
    p = subprocess.Popen(cmd, shell=True, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         executable="/bin/bash")
    for line in p.stdout:
        logf.write(line)
        if echo:
            sys.stdout.write(line)
    p.wait()
    logf.flush()
    if p.returncode:
        raise RuntimeError(f"command failed ({p.returncode}): {cmd}")


def strip_optimize(src, dst):
    """Copy a TorchScript archive without its debug members and with every .pkl member rewritten by
    pickletools.optimize (final_policy/README.md, "Exports"); the result is checked by verify_same()."""
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_STORED) as zo:
        for info in zi.infolist():
            if info.filename.endswith(".debug_pkl"):
                continue
            data = zi.read(info.filename)
            if info.filename.endswith(".pkl"):
                data = pickletools.optimize(data)
            zo.writestr(info, data, compress_type=zipfile.ZIP_STORED)


VERIFY = r"""
import sys, torch
a, b = torch.jit.load(sys.argv[1]).eval(), torch.jit.load(sys.argv[2]).eval()
torch.manual_seed(1)
for width in (360, 60):
    try:
        a.reset(); a(torch.zeros(1, width)); break
    except Exception:
        continue
worst = 0.0
for ep in range(4):
    a.reset(); b.reset()
    for t in range(512):
        x = torch.randn(1, width) * 0.5
        with torch.no_grad():
            worst = max(worst, float((a(x) - b(x)).abs().max()))
print(f"[verify] {sys.argv[2]}: input width {width}, 2048 stateful steps, max abs diff {worst}")
sys.exit(0 if worst == 0 else 1)
"""


class Runner:
    def __init__(self, man, args):
        self.man, self.a = man, args
        self.out = Path(args.out).resolve()
        self.outputs = {}

    def log(self, msg):
        print(msg, flush=True)

    def resolve(self, ref):
        """Path of a step output: this run's (or an earlier run's in --out), else the stored checkpoint."""
        if ref.startswith("repo:"):
            return REPO / ref[5:]
        sid = ref[5:] if ref.startswith("step:") else ref
        if sid in self.outputs:
            return self.outputs[sid]
        s = self.man.by_id[sid]
        p = stage_dir(self.out, s) / "output.pt"
        if p.exists() and not (self.a.use_stored_checkpoints and s["kind"] == "train"):
            return p
        st = s.get("stored") or (f"final_policy/nets/{s['net']}.pt" if s.get("net") else None)
        if not st:
            raise SystemExit(f"{sid} has no output in {self.out} and no stored file; run it first")
        if s["kind"] == "train" and not self.a.use_stored_checkpoints:
            self.log(f"[note] {sid}: not run here, using the stored checkpoint {st}")
        return REPO / st

    def ctx(self, step, sdir, tree):
        envs = self.a.num_envs or step.get("envs") or ""
        return {"envs": envs, "device": self.a.device, "repo": REPO, "tree": tree, "stage": sdir,
                "backtester": REPO / "testers/backtester"}

    def run_train(self, step):
        sid = step["id"]
        sdir = stage_dir(self.out, step)
        outp = sdir / "output.pt"
        if step["status"] == "gap" or self.a.use_stored_checkpoints:
            self.outputs[sid] = REPO / step["stored"]
            why = "gap: " + " ".join(step["gap"].split()) if step["status"] == "gap" else "--use-stored-checkpoints"
            self.log(f"[stored] {sid} -> {step['stored']} ({why})")
            return
        if outp.exists() and not self.a.force:
            self.outputs[sid] = outp
            self.log(f"[done] {sid} (output.pt exists; --force reruns it)")
            return
        tree = sdir / "tree"
        sdir.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        with open(sdir / "console.log", "a") as logf:
            self.log(f"[train] {sid} ({step['status']})")
            if not tree.exists():
                for w in materialize(self.man.tree_ops(step), tree):
                    self.log(f"[warn] {w}")
                    logf.write(f"[warn] {w}\n")
            ctx = self.ctx(step, sdir, tree)
            for dst, ref in (step.get("put") or {}).items():
                src = self.resolve(ref)
                d = tree / fill(dst, ctx)
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, d)
                logf.write(f"[put] {dst} <- {src} (sha256 {sha256(d)[:16]})\n")
            env, read = step_env(step, ctx)
            full = base_env()
            full.update(env)
            cwd = tree / step.get("cwd", ".")
            for c in step.get("pre") or []:
                stream(fill(c, ctx), cwd, full, logf)
            for c in step["run"]:
                stream(fill(c, ctx), cwd, full, logf)
            outglob = fill(step["output"], ctx)
            hits = sorted(glob.glob(outglob if os.path.isabs(outglob) else str(tree / outglob)), key=os.path.getmtime)
            if not hits:
                raise RuntimeError(f"{sid}: no output matching {step['output']}")
            if Path(hits[-1]).resolve() != outp.resolve():
                shutil.copy2(hits[-1], outp)
        (sdir / "step.json").write_text(json.dumps({
            "id": sid, "status": step["status"], "output_from": hits[-1], "output_sha256": sha256(outp),
            "env": env, "knob_lines": read, "commands": [fill(c, ctx) for c in (step.get("pre") or []) + step["run"]],
            "seconds": round(time.time() - t0)}, indent=1))
        self.outputs[sid] = outp
        self.log(f"[train] {sid} done -> {outp}")

    def run_export(self, step):
        sid = step["id"]
        sdir = stage_dir(self.out, step)
        outp = sdir / "output.pt"
        if outp.exists() and not self.a.force:
            self.outputs[sid] = outp
            self.log(f"[done] {sid} (output.pt exists)")
            return
        rec = self.man.recipes[step["recipe"]]
        if sdir.exists():
            shutil.rmtree(sdir)
        tree, work = sdir / "tree", sdir / "work"
        work.mkdir(parents=True)
        src = self.resolve(step["input"])
        with open(sdir / "console.log", "a") as logf:
            self.log(f"[export] {sid} <- {src}")
            if rec.get("tree"):
                materialize(self.man.ops(rec["tree"]), tree)
            ctx = {"repo": REPO, "tree": tree, "work": work, "in": src, "result": outp}
            full = base_env()
            full.update({k: fill(str(v), ctx) for k, v in (rec.get("env") or {}).items()})
            cwd = tree if rec.get("tree") else work
            for c in rec["run"]:
                stream(fill(c, ctx), cwd, full, logf, echo=False)
            if rec.get("result_from"):
                res = Path(fill(rec["result_from"], ctx))
                if step.get("finish") == "pickle_optimize":
                    strip_optimize(res, outp)
                    stream(f"python - {shlex.quote(str(res))} {shlex.quote(str(outp))} <<'PY'\n{VERIFY}\nPY", work, full, logf)
                else:
                    shutil.copy2(res, outp)
            if not outp.exists():
                raise RuntimeError(f"{sid}: recipe wrote no result")
            if self.a.compare_nets and step.get("net") and step["net"] != "tilt_est":
                stream(f"python {REPO}/final_policy/eqcheck.py {REPO}/final_policy/nets/{step['net']}.pt {outp} | head -1",
                       work, full, logf)
        shutil.rmtree(tree, ignore_errors=True)
        shutil.rmtree(work, ignore_errors=True)
        self.outputs[sid] = outp
        self.log(f"[export] {sid} -> {outp} (sha256 {sha256(outp)[:16]})")

    def run_assemble(self, step):
        sdir = stage_dir(self.out, step)
        sdir.mkdir(parents=True, exist_ok=True)
        nets = []
        for n in step["nets"]:
            nets += ["--net", f"{n}={self.resolve('step:export/' + n)}"]
        full = base_env()
        with open(sdir / "console.log", "a") as logf:
            self.log(f"[assemble] final_policy/build.py -> {sdir}/final.pt, checked against submission/final.pt")
            stream(f"python -I final_policy/build.py {sdir} {' '.join(shlex.quote(x) for x in nets)} --check submission/final.pt",
                   REPO, full, logf)
            stream(f"python final_policy/optimize_pi.py {sdir}/final.pt {sdir}/final_pi.pt", REPO, full, logf)
        a, b = sha256(sdir / "final_pi.pt"), sha256(REPO / "submission/final.pt")
        self.log(f"[assemble] Pi build {sdir}/final_pi.pt sha256 {a[:16]}; submission/final.pt {b[:16]} "
                 f"({'identical bytes' if a == b else 'bytes differ (optimize_pi output depends on the torch version)'})")


# ------------------------------------------------------------------------------------------------ selection
def select(man, a):
    kinds = set(a.steps.split(","))
    only = set(a.only.split(",")) if a.only else None
    ids = [s["id"] for s in man.steps]

    def find(x):
        hit = [i for i in ids if i == x] or [i for i in ids if i.startswith(x)] or [i for i in ids if x in i]
        if len(hit) != 1:
            raise SystemExit(f"'{x}' matches {len(hit)} steps: {hit[:5]}")
        return ids.index(hit[0])

    lo = find(a.from_) if a.from_ else 0
    hi = find(a.to) if a.to else len(ids) - 1
    out = []
    for s in man.steps[lo:hi + 1]:
        if s["kind"] not in kinds:
            continue
        net = s["network"] if s["kind"] == "train" else s["kind"]
        if only and net not in only and s["id"].split("/")[0] not in only:
            continue
        out.append(s)
    return out


def do_list(man):
    from collections import Counter, OrderedDict
    per = OrderedDict()
    for s in man.steps:
        if s["kind"] == "train":
            per.setdefault(s["network"], Counter())[s["status"]] += 1
    print("training stages per network (exact / caveat / gap):")
    for n, c in per.items():
        print(f"  {n:20s} {sum(c.values()):3d}   ({c['exact']} / {c['caveat']} / {c['gap']})")
    print(f"  {'total':20s} {sum(sum(c.values()) for c in per.values()):3d}")
    print(f"exports: {sum(s['kind'] == 'export' for s in man.steps)}, build: 1\n")
    for s in man.steps:
        if s["kind"] == "train":
            par = s.get("parent", "")
            rt = f"  [{s['runtime']}]" if s.get("runtime") else ""
            print(f"{s['status']:6s} {s['id']}\n         <- {par}{rt}")
        elif s["kind"] == "export":
            print(f"{s['status']:6s} {s['id']}  ({s['recipe']} recipe)\n         <- {s['input'][5:]}")
        else:
            print(f"{s['status']:6s} {s['id']}  (final_policy/build.py, {len(s['nets'])} trained nets + {len(s['stored_nets'])} stored)")


# ------------------------------------------------------------------------------------------------ dry run
CHECK = r"""
import importlib, json, os, runpy, sys
spec = json.loads(sys.argv[1])
os.chdir(spec["cwd"])
for p in reversed(spec["path"]):
    sys.path.insert(0, p)
if spec.get("import"):
    importlib.import_module(spec["import"])
else:
    sys.argv = [spec["run_path"]]
    runpy.run_path(spec["run_path"], run_name="__check__")
from mjlab.tasks.registry import list_tasks
ok = spec["task"] in list_tasks()
print(("registered " if ok else "NOT registered ") + spec["task"])
sys.exit(0 if ok else 1)
"""


def dry_run(man, a, chosen):
    errs, warns, notes = [], [], []
    E = lambda m: errs.append(m)
    pos = {s["id"]: i for i, s in enumerate(man.steps)}

    # 1. manifest structure: warm-start chains link to earlier steps, required fields present
    for s in man.steps:
        for r in man.refs(s):
            if r not in pos:
                E(f"{s['id']}: refers to unknown step {r}")
            elif pos[r] >= pos[s["id"]]:
                E(f"{s['id']}: reads {r}, which comes later")
        if s["kind"] == "train":
            need = ["stored", "folder"] + (["gap"] if s["status"] == "gap" else ["tree", "run", "output"])
            for f in need:
                if not s.get(f):
                    E(f"{s['id']}: no '{f}'")
            if s["status"] != "gap" and s.get("parent") not in (None, "scratch") and s["parent"] not in man.refs(s):
                E(f"{s['id']}: parent {s['parent']} is not read")
        if s["kind"] == "export" and s["recipe"] not in man.recipes:
            E(f"{s['id']}: unknown recipe {s['recipe']}")
    if not errs:
        notes.append(f"manifest: {len(man.steps)} steps; every warm start and input refers to an earlier step")

    # 2. stage counts against the stage folders
    for n, spec in man.networks.items():
        folders = sorted(glob.glob(str(REPO / spec["stage_folders"])))
        k = sum(s["kind"] == "train" and s["network"] == n for s in man.steps)
        (notes if k == len(folders) else errs).append(f"{n}: {k} training steps, {len(folders)} stage folders")
        for s in man.steps:
            if s["kind"] == "train" and s["network"] == n and not (REPO / s["folder"]).exists():
                E(f"{s['id']}: folder {s['folder']} missing")

    # 3. stored checkpoints and repository inputs exist, with their recorded sha256
    nsha = 0
    for s in man.steps:
        if s.get("stored"):
            p = REPO / s["stored"]
            if not p.is_file():
                E(f"{s['id']}: stored checkpoint missing: {s['stored']}")
            elif s.get("sha256"):
                nsha += 1
                if sha256(p) != s["sha256"]:
                    E(f"{s['id']}: {s['stored']} sha256 differs from the recorded one")
        for v in (s.get("put") or {}).values():
            if v.startswith("repo:") and not (REPO / v[5:]).is_file():
                E(f"{s['id']}: input missing: {v[5:]}")
        if s["kind"] == "assemble":
            for n in s["nets"] + s["stored_nets"]:
                if not (REPO / f"final_policy/nets/{n}.pt").is_file():
                    E(f"assemble: final_policy/nets/{n}.pt missing (build.py --net names must match)")
    notes.append(f"stored checkpoints: all present, {nsha} checked against their recorded sha256")

    # 4. knob lines resolve, and every warm file a knob line names is put in place or made by a pre-step
    nk = 0
    for s in man.steps:
        if s["kind"] != "train" or s["status"] == "gap":
            continue
        try:
            env, read = step_env(s, {"tree": "T", "repo": REPO, "envs": 1, "device": "cpu", "stage": "S"})
        except (ValueError, StopIteration, OSError) as e:
            E(f"{s['id']}: knobs: {e}")
            continue
        nk += len(read)
        have = set((s.get("put") or {}).keys()) | {t for c in s.get("pre") or [] for t in shlex.split(c)}
        vals = [v for v in env.values()] + [t.split("=", 1)[1] for t in env.get("EXTRA_KNOBS", "").split("+") if "=" in t]
        for v in vals:
            if re.match(r"^(logs/)?warm/[^ ]+\.pt$", v) and not any(v == h or v.startswith(h + "/") for h in have):
                E(f"{s['id']}: knob names {v}, which no put or pre-step provides")
        for c in s.get("run", []):
            for t in shlex.split(c):
                if re.match(r"^(logs/)?warm/[^ ]+\.pt$", t) and t not in have:
                    E(f"{s['id']}: command names {t}, which no put or pre-step provides")
    notes.append(f"knob lines: {nk} read from STAGE.md / training logs, all KEY=VALUE")

    # 5. trees build (patches apply), entry points and pre-step scripts exist, task registration imports
    trees = {}
    for s in chosen:
        if s["kind"] == "train" and s["status"] == "gap":
            continue
        if s["kind"] == "assemble":
            for f in ("final_policy/build.py", "final_policy/optimize_pi.py", "submission/final.pt"):
                if not (REPO / f).exists():
                    E(f"assemble: {f} missing")
            continue
        ops = man.tree_ops(s)
        key = json.dumps(ops, sort_keys=True)
        trees.setdefault(key, []).append(s)
    nimp = 0
    tmp_root = Path(tempfile.mkdtemp(prefix="train_dry_"))
    try:
        for i, (key, steps) in enumerate(trees.items()):
            ops = json.loads(key)
            tdir = tmp_root / f"t{i}"
            try:
                for w in materialize(ops, tdir):
                    if w not in warns:
                        warns.append(w)
            except TreeError as e:
                E(f"{steps[0]['id']}: tree: {e}")
                shutil.rmtree(tdir, ignore_errors=True)
                continue
            imports = {}
            for s in steps:
                if s["kind"] == "export":
                    rec = man.recipes[s["recipe"]]
                    cmds, cwd = rec["run"], (tdir if rec.get("tree") else tmp_root)
                else:
                    cmds, cwd = (s.get("pre") or []) + s["run"], tdir / s.get("cwd", ".")
                    if s.get("check"):
                        imports.setdefault(json.dumps(s["check"], sort_keys=True), s)
                for c in cmds:
                    c = fill(c, {"repo": REPO, "tree": tdir, "envs": 8, "device": "cpu", "stage": tmp_root, "work": tmp_root,
                                 "in": "IN", "result": "OUT", "backtester": REPO / "testers/backtester"})
                    toks = shlex.split(c)
                    for t in toks[:3] if toks and toks[0] in ("bash", "python") else []:
                        if t.endswith((".sh", ".py")):
                            p = Path(t) if os.path.isabs(t) else cwd / t
                            if not p.exists():
                                E(f"{s['id']}: entry point {t} not in its tree")
            for spec_json, s in imports.items():
                if a.skip_imports:
                    break
                spec = json.loads(spec_json)
                cwd = tdir / s.get("cwd", ".")
                run = {"cwd": str(cwd), "path": [str(tdir / p) for p in spec["path"]], "task": spec["task"]}
                if spec.get("import"):
                    run["import"] = spec["import"]
                else:
                    run["run_path"] = str(tdir / spec["run_path"])
                env = base_env()
                try:
                    senv, _ = step_env(s, {"tree": tdir, "repo": REPO, "envs": 8, "device": "cpu", "stage": tmp_root})
                    env.update(senv)
                except Exception:
                    pass
                env.update({"CUDA_VISIBLE_DEVICES": "", "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS", "2"),
                            "PYTHONPATH": str(tdir), "MUJOCO_GL": "egl"})
                rc, out = run_quiet([sys.executable, "-c", CHECK, json.dumps(run)], cwd, env)
                nimp += 1
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc:
                    E(f"{s['id']}: task registration import failed: {last[-300:]}")
                else:
                    print(f"[dry-run] {s['id']}: {last}", flush=True)
            shutil.rmtree(tdir, ignore_errors=True)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)
    notes.append(f"code trees: {len(trees)} distinct trees built from the repository (every patch applied), entry points present")
    if not a.skip_imports:
        notes.append(f"task registration: {nimp} imports (no GPU), each task registered")

    gaps = [s for s in man.steps if s.get("status") == "gap"]
    print("\n".join(f"[ok] {n}" for n in notes if n))
    for w in warns:
        print(f"[warn] {w}")
    print(f"[gaps] {len(gaps)} stages use their stored checkpoint: " + ", ".join(s["id"] for s in gaps))
    for e in errs:
        print(f"[FAIL] {e}")
    print("dry run: " + ("PASSED" if not errs else f"FAILED ({len(errs)} problems)"))
    return 0 if not errs else 1


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="print the stages and exit")
    ap.add_argument("--dry-run", action="store_true", help="check everything without training")
    ap.add_argument("--skip-imports", action="store_true", help="dry run without the task-registration imports")
    ap.add_argument("--only", help="networks to run (comma list: gallop, gallop_robust, gallop_sprint, slow_net_sideways, "
                                   "wheel_limit_chain, tilt_estimator, trot_gallop_chain, export, assemble)")
    ap.add_argument("--from", dest="from_", help="first step (id, id prefix or unique part)")
    ap.add_argument("--to", help="last step")
    ap.add_argument("--steps", default="train,export,assemble", help="kinds of step to run (default all)")
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--num-envs", type=int, help="override every stage's environment count")
    ap.add_argument("--out", default="train_out", help="output root (default ./train_out)")
    ap.add_argument("--use-stored-checkpoints", action="store_true",
                    help="train nothing: every stage's output is its stored checkpoint; exports and the build run")
    ap.add_argument("--compare-nets", action="store_true", help="eqcheck each exported actor against final_policy/nets")
    ap.add_argument("--force", action="store_true", help="rerun steps whose output.pt exists")
    a = ap.parse_args()
    man = Manifest()
    if a.list:
        do_list(man)
        return 0
    chosen = select(man, a)
    out = Path(a.out).resolve()
    if out == REPO or (REPO in out.parents and out.relative_to(REPO).parts[0] in STORED_DIRS):
        raise SystemExit(f"--out {out} is inside a stored folder of the repository; choose another place")
    added = restore_copies(print)
    try:
        if a.dry_run:
            return dry_run(man, a, chosen)
        r = Runner(man, a)
        for s in chosen:
            {"train": r.run_train, "export": r.run_export, "assemble": r.run_assemble}[s["kind"]](s)
        return 0
    finally:
        clean_copies(added, print)


if __name__ == "__main__":
    sys.exit(main())
