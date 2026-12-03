"""Run cases on all cores until finished or out of time. Several jobs can work at once; nothing is ever deleted:
a case is claimed by creating claims/<id>.<attempt>, finished when done/<id> exists.
usage: worker.py WORKERS BUDGET_SECONDS [--smoke]"""
import json
import os
import socket
import sys
import time
import traceback
from multiprocessing import Pool

import cases
import common

RES = common.RES
STALE_S = 420
DEADLINE = [0.0]


def claim(i):
    if (RES / "done" / f"{i:05d}").exists():
        return None
    for a in range(3):
        f = RES / "claims" / f"{i:05d}.{a}"
        try:
            fd = os.open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            return a
        except FileExistsError:
            if time.time() - f.stat().st_mtime < STALE_S:
                return None
    return None


def one(case):
    if time.time() > DEADLINE[0]:
        return "late"
    a = claim(case["id"])
    if a is None:
        return "skip"
    try:
        import run
        M = run.run(case, a)
        with open(RES / "metrics" / f"{socket.gethostname()}_{os.getpid()}.jsonl", "a") as f:
            f.write(json.dumps(M, separators=(",", ":")) + "\n")
        (RES / "done" / f"{case['id']:05d}").write_text(M["data"])
        return "ok"
    except Exception:  # noqa: BLE001
        (RES / "errors" / f"{case['id']:05d}.{a}.txt").write_text(json.dumps(case) + "\n" + traceback.format_exc())
        return "error"


def smoke_set(cs):
    pick = {}
    for c in cs:
        key = (c["block"], c["terrain"] if c["block"] in ("A2", "G") else "",
               c["payload"] if c["block"] == "B" and c["payload"] in ("P4", "P13", "P14", "P15") else "")
        if c["block"] == "G" and c["terrain"] not in ("flat", "gravel", "r25_h000"):
            continue
        if key not in pick or (abs(c["cmd"][0] - 4) < 1e-9 and abs(pick[key]["cmd"][0] - 4) > 1e-9):
            pick[key] = c
    extra = [c for c in cs if c["block"] == "A1" and c["cmd"] in ([0.0, 0.0, 0.0], [8.5, 0.0, 0.0]) and c["rep"] == 0]
    extra += [c for c in cs if c["block"] == "C" and c["latency"] == 40 and c["terrain"] == "flat"][:3]
    extra += [c for c in cs if c["block"] == "Cs" and c["sensor_delay"] == 20 and c["terrain"] == "flat"][:2]
    return list({c["id"]: c for c in list(pick.values()) + extra}.values())


if __name__ == "__main__":
    workers, budget = int(sys.argv[1]), float(sys.argv[2])
    for d in ("claims", "done", "metrics", "errors", "data"):
        (RES / d).mkdir(parents=True, exist_ok=True)
    cs = cases.make()
    if "--smoke" in sys.argv:
        todo = smoke_set(cs)
    else:
        todo = [cs[i] for i in cases.order(cs)]
    sel = common.selected_ids()
    if sel is not None and "--smoke" not in sys.argv:
        todo = [c for c in todo if c["id"] in sel]
    if os.environ.get("RUN_BLOCKS"):                     # add-on runs: only these blocks (e.g. "R"), the rest is already done
        keep = set(os.environ["RUN_BLOCKS"].split(","))
        todo = [c for c in todo if c["block"] in keep]
    DEADLINE[0] = time.time() + budget
    common.load_drivelab()
    import run  # noqa: F401  preload before the workers fork
    t0, n = time.time(), dict(ok=0, skip=0, late=0, error=0)
    walls = 0
    print(f"{len(cs)} cases in the protocol, {len(todo)} in this job, {workers} workers", flush=True)
    with Pool(workers, maxtasksperchild=60) as pool:
        for r in pool.imap_unordered(one, todo, chunksize=1):
            n[r] += 1
            if r in ("ok", "error") and (n["ok"] + n["error"]) % (5 if "--smoke" in sys.argv else 200) == 0:
                print(f"{n} after {time.time() - t0:.0f} s", flush=True)
    done = len(list((RES / "done").iterdir()))
    print(f"job finished: {n}, {time.time() - t0:.0f} s; done in total {done} of {len(cs)}", flush=True)
