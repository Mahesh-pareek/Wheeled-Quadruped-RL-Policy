"""Side-by-side risk table from scans/<run>.txt: python3 -I table.py <run> ...  (key numbers per case)"""
import re, sys
keys = [("SAFE|FAIL", r"(SAFE|FAIL\S*)"), ("v2s", r"v2s ([\d.]+)"), ("tilt", r"tilt\s+([\d.]+)"), ("1wh%", r"1 wheel\s+([\d.]+)%"),
        ("roll", r"max\|\s*([\d.]+)\|\s+pitch"), ("pitch+", r"pitch max\s+\+?([-\d.]+)"), ("hip95", r"hip95\s+([\d.]+)"),
        ("calf", r"calf ([\d.]+)x"), ("clip%", r"clip\s+([\d.]+)%"), ("drift", r"drift ([\d.]+) m"), ("FLdx", r"FL\s+([-+\d.]+)"),
        ("RLdx", r"RL\s+([-+\d.]+)")]
for run in sys.argv[1:]:
    txt = open(f"scans/{run}.txt").read()
    blocks = re.split(r"\n  (?=\S)", txt.split("\n", 1)[1])
    print(f"== {run}\n  {'case':22s} " + " ".join(f"{k:>6s}" for k, _ in keys))
    for b in blocks:
        if not b.strip() or b.startswith("0"):
            continue
        name = b.split()[0]
        vals = []
        for k, rx in keys:
            m = re.search(rx, b); vals.append(m.group(1)[:6] if m else "-")
        print(f"  {name[:22]:22s} " + " ".join(f"{v:>6s}" for v in vals))
