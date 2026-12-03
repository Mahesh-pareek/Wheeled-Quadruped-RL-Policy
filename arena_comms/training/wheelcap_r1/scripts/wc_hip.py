"""Hip (abduction) excursion per wheel-cap variant (pc-b's request on PR #51, 3 Dec). usage: wc_hip.py ITER VARIANT...
Hip axis +x, default 0: left legs (FL, RL) tuck in at negative q, right legs (FR, RR) at positive q.
Per run: tuck = worst leg's inward angle, splay = worst leg's outward angle (rad, >= 0), over the whole run.
Tipped runs (tilt >= 70 deg, as event E2) are left out of the stats and counted separately."""
import glob, gzip, json, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np

LEGS = ("FL", "FR", "RL", "RR"); HIP = (0, 4, 8, 12); SIGN_IN = (-1, 1, -1, 1)


def one(f):
    try:
        d = json.load(gzip.open(f))
    except Exception:
        return None
    q = np.asarray(d["rec"]["q"], float)[:, HIP]
    c = d["case"]
    ins = np.stack([SIGN_IN[i] * q[:, i] for i in range(4)], 1)
    return dict(block=c["block"], terrain=c["terrain"], cmd=c["cmd"], payload=c.get("payload", "P0"), push=bool(c.get("push")),
                tipped=bool(max(d["rec"]["tilt"]) >= 70.0), qmin=q.min(0).tolist(), qmax=q.max(0).tolist(),
                tuck=float(max(ins.max(), 0)), splay=float(max((-ins).max(), 0)), tuck_leg=LEGS[int(ins.max(0).argmax())],
                tuck_p95_time=float(np.percentile(ins.max(1), 95)))


def stats(v):
    v = np.asarray(v, float)
    return None if not len(v) else dict(n=int(len(v)), p50=round(float(np.median(v)), 3), p95=round(float(np.percentile(v, 95)), 3), max=round(float(v.max()), 3))


out = {}
it = sys.argv[1]
for var in sys.argv[2:]:
    fs = sorted(glob.glob(f"{it}/res_{var}/data/*.json.gz"))
    with ProcessPoolExecutor(16) as ex:
        rs = [r for r in ex.map(one, fs, chunksize=32) if r]
    ok = [r for r in rs if not r["tipped"]]
    o = dict(runs=len(rs), tipped=len(rs) - len(ok))
    o["per_leg_q"] = {L: dict(min=round(min(r["qmin"][i] for r in ok), 3), max=round(max(r["qmax"][i] for r in ok), 3),
                              min_p1=round(float(np.percentile([r["qmin"][i] for r in ok], 1)), 3),
                              max_p99=round(float(np.percentile([r["qmax"][i] for r in ok], 99)), 3)) for i, L in enumerate(LEGS)}
    o["tuck_all"], o["splay_all"] = stats([r["tuck"] for r in ok]), stats([r["splay"] for r in ok])
    o["tuck_time_p95_all"] = stats([r["tuck_p95_time"] for r in ok])
    six = [r for r in ok if r["block"] == "A1" and r["cmd"] == [6.0, 0.0, 0.0]]
    o["flat_vx6_straight"] = dict(tuck=stats([r["tuck"] for r in six]), splay=stats([r["splay"] for r in six]))
    plain = [r for r in ok if r["payload"] == "P0" and not r["push"] and r["block"] in ("A1", "R")]
    bands = (("<3", -9, 3), ("3-5", 3, 5), ("5-7", 5, 7), (">=7", 7, 99))
    o["tuck_by_vx"] = {b: stats([r["tuck"] for r in plain if lo <= r["cmd"][0] < hi]) for b, lo, hi in bands}
    o["splay_by_vx"] = {b: stats([r["splay"] for r in plain if lo <= r["cmd"][0] < hi]) for b, lo, hi in bands}
    o["tuck_leg_counts"] = {L: sum(r["tuck_leg"] == L for r in ok) for L in LEGS}
    out[var] = o
    print("==", var, json.dumps(o), flush=True)
json.dump(out, open(f"{it}/wc_hip.json", "w"), indent=1)
