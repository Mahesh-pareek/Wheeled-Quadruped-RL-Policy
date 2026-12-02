import csv, json, glob, os, sys, collections, statistics as st
S = sys.argv[1]; la, lb = sys.argv[2], sys.argv[3]
def load(l, s):
    rows = list(csv.DictReader(open(f"{S}/results/{l}/{s}/summary.csv")))
    h = {f.split(os.sep)[-3]: json.load(open(f))["min_base_height_m"]
         for f in glob.glob(f"{S}/results/{l}/{s}/cases/*/analysis/min_base_height.json")}
    g = collections.defaultdict(list)
    for r in rows: g[r["scenario_id"]].append((r, h.get(r["case_id"])))
    return g
def m(R):
    t17 = sum(max(float(r["max_roll_abs_deg"]), float(r["max_pitch_abs_deg"])) >= 17 for r, _ in R)
    hs = [x for _, x in R if x is not None]
    return (sum(r["fell"] == "True" for r, _ in R), sum(r["mission_success"] == "True" for r, _ in R), t17,
            min(hs) if hs else float("nan"), st.mean(float(r["progress_fraction"]) for r, _ in R),
            max(float(r["max_sustained_forward_2s_mps"] or 0) for r, _ in R))
for s in sys.argv[4:]:
    A, B = load(la, s), load(lb, s)
    print(f"\n{s}: scenario | fell | mission | tilt>=17 | min h | progress | best2s | {lb} mission reasons")
    for sid in A:
        a, b = m(A[sid]), m(B[sid])
        rs = collections.Counter(x.strip() for r, _ in B[sid] for x in r.get("mission_failure_reasons", "").strip("[]").replace("'", "").split(",") if x.strip())
        print(f"{sid[:34]:34s} {a[0]}/{b[0]} | {a[1]}/{b[1]} | {a[2]}/{b[2]} | {a[3]:.2f}/{b[3]:.2f} | {a[4]:.2f}/{b[4]:.2f} | {a[5]:.1f}/{b[5]:.1f} | {dict(rs.most_common(2))}")
