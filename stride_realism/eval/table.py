"""Per-case table of PR #22 runs: python3 -I table.py <run_dir> [...]"""
import csv, sys
for run in sys.argv[1:]:
    rows = list(csv.DictReader(open(f"{run}/summary.csv")))
    safe = sum(r["safety_pass"] == "True" for r in rows)
    print(f"== {run.rstrip('/').split('/')[-1]}: safe {safe}/{len(rows)}, mean vx {sum(float(r['achieved_vx_mean'] or 0) for r in rows)/len(rows):.2f}")
    for r in rows:
        print(f"  {r['scenario_id'][:44]:44s} vx {float(r['achieved_vx_mean'] or 0):5.2f} prog {float(r['progress_fraction'] or 0):.2f} "
              f"fin {r['finish_100m_s'][:5] or '-':5s} safe {r['safety_pass'][0]} {r['failure_reasons'] if r['failure_reasons'] != '[]' else ''}")
