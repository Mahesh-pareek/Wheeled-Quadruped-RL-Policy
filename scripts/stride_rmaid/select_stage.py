"""Test every saved checkpoint of a stage with PR #14's own triage, pick the best.

Modes (PR #14's ``STRIDE_TRIAGE`` / benchmark modes):
  speed     PR #14's continue_stage gate: 100 m dashes at commands 8.5 and 9.5;
            a candidate passes if both finish safely with no self-contact; score =
            the lower of the two sustained speeds; must reach 7.3 m/s.
  triage    benchmark.py --mode triage (flat dashes at the stage's commands, 5 kg
            centred and offset payload, yaw and tracking cases). Fails on any fall.
            Score = mean dash speed / command (capped at 1) + mean yaw score + mean
            tracking score.
  control   benchmark.py --mode control (21 tracking cases incl. 5 kg, transitions).
            Fails on any fall. Score = mean tracking score.
  recovery  PR #14's recovery triage: flat 5.5, 8 cm and 12 cm bump lanes at 3.5,
            with steering. Fails on any fall, lost lane or self-contact. Score =
            mean course speed.

PR #14 picked some stages by these tests and some by hand. If no candidate
passes, the checkpoint PR #14 handed on (pr14_pick) is used and flagged.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _run(cmd, log):
    with open(log, "a") as stream:
        stream.write("$ " + " ".join(map(str, cmd)) + "\n")
        stream.flush()
        subprocess.run([str(c) for c in cmd], check=True, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)


def _rows(summary):
    return json.loads(Path(summary).read_text())["runs"]


def _group(rows, key):
    grouped = {}
    for row in rows:
        grouped.setdefault(Path(str(row[key])).parent.name if key == "policy_path" else str(row["policy"]), []).append(row)
    return grouped


def triage(mode, packages, out, workers, commands=None, smoke=False, log=None):
    """Return {package name: dict(valid, score, detail)}."""
    out = Path(out)
    log = log or out.with_suffix(".log")
    policies = [str(Path(p) / "final.pt") for p in packages]
    py = sys.executable
    results = {}
    if mode in ("speed", "recovery"):
        sys.path.insert(0, str(ROOT / "scripts"))
        import scorecard_dhav1w as sc
        if mode == "speed":
            duration = 6.0 if smoke else 25.0
            jobs = [sc._job(f"nominal_cmd{c:g}", "dash", c, duration, stand=0., ramp=0., steer=False,
                            stop_at_x=100.) for c in ((8.5,) if smoke else (8.5, 9.5))]
        else:
            jobs = [sc._job(f"recovery_{t}_{s}", "dash", s, 4.0 if smoke else 12., terrain=t, stand=.5, ramp=1.,
                            steer=True, stop_at_x=35.)
                    for t, s in ([("flat", 5.5)] if smoke else [("flat", 5.5), ("lane:0.08", 3.5), ("lane:0.12", 3.5)])]
        jobs_path = out.parent / f"{out.name}_jobs.json"
        jobs_path.write_text(json.dumps(jobs, indent=1) + "\n")
        _run([py, "scripts/stride_control/speed_campaign.py", "--policies", *policies, "--jobs", jobs_path,
              "--out", out, "--workers", workers], log)
        grouped = {}
        for row in _rows(out / "summary.json"):
            grouped.setdefault(Path(row["policy"]).parent.name, []).append(row)
        for name, rows in grouped.items():
            safe = len(rows) == len(jobs) and all(r["accepted_dash"] or (smoke and not r["fell"]) for r in rows) \
                and not any(r.get("self_collision") for r in rows)
            if mode == "speed":
                score = min(r["steady_forward_world_mps"] for r in rows)
                valid = safe and (smoke or score >= 7.3)
            else:
                # Course speed; a run that ends before the line scores its distance per second.
                score = sum((r.get("dash_avg_v") or r.get("useful_progress_m", 0.0) / max(r.get("elapsed_sim_s", 1.0), 1e-6))
                            for r in rows) / len(rows)
                valid = safe and not any(r.get("lost_lane") for r in rows)
            results[name] = dict(valid=bool(valid), score=float(score),
                                 detail={r["name"]: r.get("steady_forward_world_mps") for r in rows})
        return results
    if smoke:
        # Fine-physics benchmark batteries take hours on a laptop; smoke checks the plumbing only.
        commands = (commands or [5.5])[:1]
    _run([py, "scripts/stride_control/benchmark.py", "--policies", *policies, "--out", out,
          "--workers", workers, "--mode", mode, "--commands", *[str(c) for c in (commands or [5.5, 6.5])]], log)
    grouped = {}
    for row in _rows(out / "summary.json"):
        grouped.setdefault(row["policy"], []).append(row)
    for name, rows in grouped.items():
        fell = any(r.get("fell") for r in rows)
        tracks = [r["track_score"] for r in rows if "track_score" in r]
        track = sum(tracks) / len(tracks) if tracks else 0.0
        if mode == "control":
            score = track
        else:
            dashes = [min(1.0, (100.0 / r["dash_time"]) / r["job"]["cmd_vx"]) if r.get("dash_time") else 0.0
                      for r in rows if r["job"]["kind"] == "dash"]
            yaws = [r["yaw_score"] for r in rows if "yaw_score" in r]
            score = (sum(dashes) / max(len(dashes), 1)) + (sum(yaws) / max(len(yaws), 1)) + track
        results[name] = dict(valid=not fell, score=float(score), detail=dict(cases=len(rows), fell=fell))
    return results


def choose(results, pr14_pick, names):
    valid = {k: v for k, v in results.items() if v["valid"]}
    if valid:
        best = max(valid, key=lambda k: valid[k]["score"])
        return best, dict(rule="best passing candidate", fallback=False)
    fallback = pr14_pick if pr14_pick in names else sorted(names, key=_order)[-1]
    return fallback, dict(rule="no candidate passed; PR #14's hand-over checkpoint used", fallback=True)


def _order(name):
    tail = name.split("_")[-1]
    return -1 if tail == "initial" else int(tail) if tail.isdigit() else 10**9
