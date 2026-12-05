"""set_wheel_clip.py <repo_dir> [--clip 33] [--vnl 45]: rewrite the wheel limits of a copy of the policy tree (policy/clamp_consts.json
and submission/deploy.yaml): velocity targets clipped to +-clip rad/s, motor no-load speed vnl. This submission used --clip 33 --vnl 45."""
import argparse, json, re
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("repo"); ap.add_argument("--clip", type=float, default=33.0); ap.add_argument("--vnl", type=float, default=37.635)
a = ap.parse_args(); r = Path(a.repo)
# clamp constants
f = r / "policy/clamp_consts.json"; c = json.loads(f.read_text())
for k in c["wheel_cols"]:
    c["v_nl"][k] = a.vnl; c["target_lo"][k] = -a.clip; c["target_hi"][k] = a.clip
f.write_text(json.dumps(c, indent=1))
# deploy.yaml, text-level so the file keeps its layout
f = r / "submission/deploy.yaml"; s = f.read_text()
s, n1 = re.subn(r"(clip:\n\s+\w+_wheel_joint:\n\s+- )-45\.0(\n\s+- )45\.0", lambda m: f"{m.group(1)}-{a.clip}{m.group(2)}{a.clip}", s)
s, n2 = re.subn(r"(  velocity_limit:\n(?:  - [\d.]+\n)*?)", lambda m: m.group(1), s)
blk = re.search(r"  velocity_limit:\n((?:  - [\d.]+\n)+)", s)
vals = blk.group(1).splitlines(); new = [("  - %s" % a.vnl) if line.strip() == "- 45.0" else line for line in vals]
s = s.replace(blk.group(1), "\n".join(new) + "\n")
f.write_text(s)
print(f"wheel clip replacements: {n1} (expect 4); velocity_limit 45.0 -> {a.vnl}: {sum(1 for v in vals if v.strip() == '- 45.0')} (expect 4)")
