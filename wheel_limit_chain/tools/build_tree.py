"""build_tree.py <gallop_training|slow_training|stride_training> <out_dir>: rebuild a training tree exactly as it was trained.

Each folder in wheel_limit_chain/code/ holds only the files that tree changed or added; MANIFEST.tsv lists every code file of
the tree, where it comes from (this folder, or a file of this repository) and its sha256. The repository's robot model
(xterra_loco/mjlab/assets/) is copied in as well. Every file is checked against its sha256, with LF line ends (as git stores them)."""
import hashlib, pathlib, shutil, sys

CHAIN = pathlib.Path(__file__).resolve().parent.parent
REPO = CHAIN.parent
tree, out = sys.argv[1], pathlib.Path(sys.argv[2])
code = CHAIN / "code" / tree
bad = 0
for line in (code / "MANIFEST.tsv").read_text(encoding="utf-8").splitlines():
    if not line or line.startswith("#"):
        continue
    rel, src, digest = line.split("\t")
    data = ((code / rel).read_bytes() if src == "own" else (REPO / src[5:]).read_bytes()).replace(b"\r\n", b"\n")   # text files compared with LF line ends
    if hashlib.sha256(data).hexdigest() != digest:
        print("sha256 mismatch:", rel); bad += 1
    dst = out / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
shutil.copytree(REPO / "xterra_loco" / "mjlab" / "assets", out / "xterra_loco" / "mjlab" / "assets", dirs_exist_ok=True)
for p in (REPO / "final_policy" / "hip_clamp.py", REPO / "final_policy" / "euler_gallop.py"):
    (out / "policy").mkdir(exist_ok=True); shutil.copy(p, out / "policy" / p.name)
sys.exit(f"{bad} files differ from the manifest" if bad else print(f"built {tree} -> {out}"))
