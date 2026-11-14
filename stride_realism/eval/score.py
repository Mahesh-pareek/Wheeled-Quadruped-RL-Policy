"""Rank PR #22 runs: [SUITE=rob] python3 -I score.py <tag> [...]  (reads results/<tag>__real, or __$SUITE, and __ideal)
score = mean achieved vx over all realistic cases, counting unsafe cases as 0 m/s."""
import csv, os, sys
D = os.path.dirname(os.path.abspath(__file__))
v = lambda r: float(r["achieved_vx_mean"] or 0)


def hard(t):
    """Same score on the `hard` preset run, if there is one."""
    p = f"{D}/results/{t}__hard/summary.csv"
    H = list(csv.DictReader(open(p))) if os.path.exists(p) else []
    if not H:
        return ""
    safe = [r["safety_pass"] == "True" for r in H]
    return f"  | HARD {sum(v(r)*s for r, s in zip(H, safe))/len(H):.2f} safe {sum(safe)}/{len(H)}"
for t in sys.argv[1:]:
    try:
        R = list(csv.DictReader(open(f"{D}/results/{t}__{os.environ.get('SUITE', 'real')}/summary.csv")))
    except FileNotFoundError:
        R = []
    if not R:
        print(f"{t:26s} missing"); continue
    I = f"{D}/results/{t}__ideal/summary.csv"
    ideal = v(next(csv.DictReader(open(I)))) if os.path.exists(I) else float("nan")
    safe = [r["safety_pass"] == "True" for r in R]
    env = [r for r in R if r["scenario_id"].endswith("__realistic")]
    print(f"{t:26s} score {sum(v(r)*s for r, s in zip(R, safe))/len(R):.2f}  safe {sum(safe)}/{len(R)}  "
          f"selfcoll {sum('self_collision' in r['failure_reasons'] for r in R)}  fell {sum(r['fell'] == 'True' for r in R)}  "
          f"flat0/flat5/grass/marble " + "/".join(f"{v(r):.2f}" for r in env) + f"  ideal {ideal:.2f}" + hard(t))
