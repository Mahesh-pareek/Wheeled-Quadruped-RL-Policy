#!/bin/bash
# bash score_tests.sh, after run_tests.sh, in the same folder W: roll-lock score per rl_/of_ result (score_rolllock_suite.py),
# sustained speed per load_ result, 0 -> 8.5 speed trace per dash_ result (suite dash_0_to_8p5_ms.json). Writes run/scores.txt.
cd "${W:-.}"; mkdir -p run; R=results; S=run/scores.txt; : > $S
for d in $R/rl_* $R/of_*; do [ -d $d ] || continue; [[ $d == *.log ]] && continue; python3 score_rolllock_suite.py $(basename $d) $d 2>&1 | tail -1 | sed "s/^Traceback.*/FAIL $(basename $d)/" >> $S; done
python3 - >> $S <<'PY'
import csv, glob, os
for d in sorted(glob.glob("results/load_*")):
    if not os.path.isdir(d) or not os.path.exists(d+"/summary.csv"): continue
    rows = sorted(csv.DictReader(open(d+"/summary.csv")), key=lambda r: r["scenario_id"])
    print("LOAD", os.path.basename(d)[5:], " ".join(f"{r['scenario_id'][5:]}:{float(r['max_sustained_forward_2s_mps'] or 0):.2f}{'F' if r['fell']=='True' else ''}{'X' if r['status']!='completed' else ''}" for r in rows))
for d in sorted(glob.glob("results/dash_*")):
    f = glob.glob(d+"/cases/*/analysis/timeseries_policy.csv")
    if not f: continue
    r = list(csv.DictReader(open(f[0])))
    print("DASH", os.path.basename(d)[5:], " ".join(f"{float(x['t']):.0f}:{float(x['v_x']):.2f}" for x in r[::50][:11]))
PY
echo SCORE_DONE >> $S
