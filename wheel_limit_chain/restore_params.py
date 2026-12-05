"""restore_params.py <history.yaml> <entry> <out_dir>: write agent.yaml, deploy.yaml and env.yaml of one round or stage,
rebuilt from the base files and that entry's diffs, and check each against its sha256."""
import hashlib, pathlib, re, sys

hist, entry, out = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
stages = hist.resolve().parent.parent if hist.resolve().parent.name != "stages" else hist.resolve().parent
while stages.name != "stages":
    stages = stages.parent
lines = hist.read_text(encoding="utf-8").splitlines()
base = {m.group(1): m.group(2) for m in (re.match(r"^  (\S+\.yaml): (\S+)$", l) for l in lines) if m}
i = lines.index(f"  - name: {entry}")
j = next((k for k in range(i + 1, len(lines)) if lines[k].startswith("  - name: ")), len(lines))
block = lines[i:j]

def apply(text, patch):
    src = text.splitlines(True); res = []; pos = 0
    for hunk in re.split(r"(?m)^(?=@@)", patch):
        if not hunk.startswith("@@"):
            continue
        m = re.match(r"@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@", hunk)
        start, count = int(m.group(1)), int(m.group(2) if m.group(2) is not None else 1)
        if count == 0:
            start += 1
        res += src[pos:start - 1]; pos = start - 1 + count
        res += [l[1:] for l in hunk.splitlines(True)[1:] if l.startswith("+")]
    return "".join(res + src[pos:])

def read_base(ref):
    """A base file; one stored once (repo root COPIES.tsv) or as a patch (NEAR_COPIES.tsv) is read from those."""
    p = stages / ref
    if p.exists():
        return p.read_bytes()
    top = stages.parent.parent; rel = p.resolve().relative_to(top.resolve()).as_posix()
    for row in (top / "COPIES.tsv").read_text().splitlines():
        c = row.split("\t")
        if len(c) == 3 and c[1] == rel:
            return (top / c[2]).read_bytes()
    import shutil, subprocess, tempfile
    for row in (top / "NEAR_COPIES.tsv").read_text().splitlines():
        c = row.split("\t")
        if len(c) == 5 and c[1] == rel:
            with tempfile.TemporaryDirectory() as t:
                f = pathlib.Path(t) / "f"; shutil.copy(top / c[2], f)
                subprocess.run(["patch", "--quiet", "--no-backup-if-mismatch", "-r", "/dev/null", str(f)],
                               stdin=open(top / c[3], "rb"), check=True)
                return f.read_bytes()
    raise FileNotFoundError(p)

out.mkdir(parents=True, exist_ok=True); bad = 0
for f, ref in base.items():
    text = read_base(ref).replace(b"\r\n", b"\n").decode("utf-8")
    k = block.index(f"      {f}:")
    digest = block[k + 1].split(": ", 1)[1]
    patch = []
    if k + 2 < len(block) and block[k + 2].strip() == "diff: |":
        for l in block[k + 3:]:
            if not l.startswith("          "):
                break
            patch.append(l[10:] + "\n")
    text = apply(text, "".join(patch)) if patch else text
    if hashlib.sha256(text.encode()).hexdigest() != digest:
        print("sha256 mismatch:", f); bad += 1
    (out / f).write_text(text, encoding="utf-8", newline="\n")
sys.exit(f"{bad} files differ" if bad else print(f"restored {entry} -> {out}"))
