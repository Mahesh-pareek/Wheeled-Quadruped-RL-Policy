"""Rebuild each slow_net_sideways stage's params/{agent,env,deploy}.yaml from its params/overrides.yaml.

  python multi_net_policy_training/slow_net_sideways/restore_params.py           # write every stage's three files, check each sha256
  python multi_net_policy_training/slow_net_sideways/restore_params.py 07 12     # only these stages (by number or folder name)
  python multi_net_policy_training/slow_net_sideways/restore_params.py --check   # rebuild in memory and check; write nothing
  python multi_net_policy_training/slow_net_sideways/restore_params.py --clean   # remove the written files (only those that still match)

In overrides.yaml each file names what it is built from (a ../slow_net/ params file or an earlier stage's file), the
sha256 of the result, the settings that differ (for reading) and a unified diff without context. The rebuilt files are
byte-identical to the ones the stage was trained with. Same format as gallop_chain/restore_params.py. Standard library only.
"""
import hashlib, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
STAGES = HERE
FILES = ("agent.yaml", "env.yaml", "deploy.yaml")


def read_overrides(stage):
    """{file: {"from": str, "sha256": str, "diff": str}} parsed from <stage>/params/overrides.yaml."""
    out, cur, in_diff = {}, None, False
    for line in (STAGES / stage / "params" / "overrides.yaml").read_text(encoding="utf-8").splitlines():
        if in_diff:
            if line.startswith("    "):
                cur["diff"].append(line[4:] + "\n")
                continue
            in_diff = False
        if not line.strip() or line.startswith("#"):
            continue
        m = re.match(r"^(\S+\.yaml):$", line)
        if m:
            cur = out[m.group(1)] = {"diff": []}
            continue
        m = re.match(r"^  (from|sha256): (\S+)$", line)
        if m:
            cur[m.group(1)] = m.group(2)
        elif line == "  diff: |":
            in_diff = True
    for v in out.values():
        v["diff"] = "".join(v["diff"])
    return out


def apply(text, patch):
    """Apply a unified diff without context lines (diff -U0) to text."""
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


_memo = {}


def build(stage, name):
    """The stage's file as text; its source (a base file or an earlier stage's file) is built first."""
    key = (stage, name)
    if key not in _memo:
        o = read_overrides(stage)[name]
        src = o["from"]
        m = re.match(r"^(\d\d_[^/]+)/params/(\S+\.yaml)$", src)
        if m:  # an earlier stage's file
            base = build(m.group(1), m.group(2))
        else:  # a stored file of the repo, relative to this folder
            base = (HERE / src).read_bytes().decode("utf-8")
        text = apply(base, o["diff"]) if o["diff"] else base
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != o["sha256"]:
            raise SystemExit(f"FAILED: {stage}/params/{name} does not match its sha256")
        _memo[key] = text
    return _memo[key]


def main(argv):
    check = "--check" in argv; clean = "--clean" in argv
    picks = [a for a in argv if not a.startswith("--")]
    stages = sorted(p.name for p in STAGES.iterdir() if (p / "params" / "overrides.yaml").exists())
    if picks:
        stages = [s for s in stages if any(s == p or s.split("_")[0] == p.zfill(2) for p in picks)]
    n = 0
    for s in stages:
        for name in FILES:
            dst = STAGES / s / "params" / name
            if clean:
                o = read_overrides(s)[name]
                if dst.exists() and hashlib.sha256(dst.read_bytes()).hexdigest() == o["sha256"]:
                    dst.unlink(); n += 1
                continue
            text = build(s, name)
            if not check:
                dst.write_bytes(text.encode("utf-8"))
            n += 1
    if clean:
        print(f"removed {n} files")
    else:
        print(f"{'checked' if check else 'restored'} {n} files of {len(stages)} stages: all match their sha256")


if __name__ == "__main__":
    main(sys.argv[1:])
