"""Zip the final report with everything it links to, for sharing. usage: package.py RESULTS_FOLDER OUT.zip"""
import json
import os
import re
import sys
import zipfile
from pathlib import Path
from urllib.parse import unquote

R, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
cfg = json.loads((R / "policy.json").read_text())
s = (R / f"PR{cfg['pr']}_FINAL_REPORT.html").read_text()
refs = {unquote(m[1]) for m in re.findall(r"""(?:src|href|poster|data-v)=(["'])(.*?)\1""", s) if not m[1].startswith("#") and "$" not in m[1]}
refs |= set(re.findall(r"background-image:url\(([^)]+)\)", s)) | set(re.findall(r'"((?:report_full/reg|clips)/[^"]+\.(?:png|mp4))"', s))
missing = sorted(r for r in refs if not (R / r).is_file())
assert not missing, f"missing files: {missing[:5]}"
top = f"PR{cfg['pr']}_report/"
readme = (f"PR #{cfg['pr']} (commit {cfg['commit']}) test report. Simulation only.\n\n1. Unzip the whole file.\n2. Open OPEN_THIS_REPORT.html in a browser.\n\n"
          "Keep the folders next to the page. metrics_all.json holds the numbers and events of every run; raw run data is not included.\n")
with zipfile.ZipFile(out, "x", allowZip64=True) as z:
    z.writestr(top + "OPEN_THIS_REPORT.html", s, compress_type=zipfile.ZIP_DEFLATED)
    z.writestr(top + "README.txt", readme, compress_type=zipfile.ZIP_DEFLATED)
    for f in ("metrics_all.json", "index.json", "policy.json"):
        z.write(R / f, top + f, compress_type=zipfile.ZIP_DEFLATED)
    for r in sorted(refs):
        z.write(R / r, top + r, compress_type=zipfile.ZIP_STORED)
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    print(f"{out}: {out.stat().st_size / 1e6:.0f} MB, {len(z.namelist())} files, verified")
