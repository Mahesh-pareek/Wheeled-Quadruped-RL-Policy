"""Arena fast-case summary: python3 -I arena.py <run_dir> [...] -> unsafe / fell / mean vx per case (stress, 8 trials)."""
import csv, collections, sys
for t in sys.argv[1:]:
    R = list(csv.DictReader(open(f"{t}/summary.csv")))
    by = collections.defaultdict(list)
    for r in R: by[r["scenario_id"]].append(r)
    u = lambda rs: sum(r["safety_pass"] != "True" for r in rs)
    print(f"== {t}: runs {len(R)} unsafe {u(R)} fell {sum(r['fell'] == 'True' for r in R)} "
          f"mean vx {sum(float(r['achieved_vx_mean'] or 0) for r in R)/len(R):.2f}  | " +
          " ".join(f"{k.split('__')[1][:14]}:{u(rs)}" for k, rs in by.items() if u(rs)))
