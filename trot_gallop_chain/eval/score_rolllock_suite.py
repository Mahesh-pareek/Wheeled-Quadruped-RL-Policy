"""score_rolllock_suite.py LABEL RESULT_DIR: roll-lock score of one back-tester result on suites/rolllock_suite.json (either floor).
Per case the last command segment (gait_labeler.analyse): speed and gait letter; a case counts as a lock when that
segment is rolling (no stepping) while the command is at least 2.5 m/s. F = fell, L = lock. Prints one line."""
import sys, glob, csv
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # gait_labeler.py sits next to this file
from gait_labeler import analyse
X, R = sys.argv[1], sys.argv[2]
fell = {r["scenario_id"]: r["fell"] == "True" for r in csv.DictReader(open(R + "/summary.csv"))}
L = 0; out = []
for c in sorted(glob.glob(R + "/cases/*/")):
    sid = c.rstrip("/").split("/")[-1][5:-5]; seg = analyse(c)[-1]; lk = seg[8] == "roll" and seg[0] >= 2.5; L += lk
    out.append(f"{sid}:{seg[9]:.2f}{seg[8][0]}{'F' if fell.get(sid) else ''}{'L' if lk else ''}")
print(f"ROLLLOCK {X} locks={L} falls={sum(fell.values())} " + " ".join(out), flush=True)
