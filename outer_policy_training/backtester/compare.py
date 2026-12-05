import argparse
import csv
import json
from pathlib import Path


def compare(baseline, candidate):
    base_manifest = json.loads((baseline / "manifest.json").read_text())
    candidate_manifest = json.loads((candidate / "manifest.json").read_text())
    for key in ("suite_sha256", "model_sha256s", "asset_sha256s", "source_sha256s", "base_seed", "mode", "packages", "execution_options", "seed_scheme"):
        if base_manifest.get(key) != candidate_manifest.get(key):
            raise ValueError(f"incomparable backtests: {key} differs")
    collections = []
    for folder in (baseline, candidate):
        with (folder / "summary.csv").open() as f:
            rows = list(csv.DictReader(f))
        collections.append({(r["scenario_id"], r["trial"], r["seed"]): r for r in rows})
    if collections[0].keys() != collections[1].keys():
        raise ValueError("incomparable backtests: scenario/trial/seed coverage differs")
    expected = len(base_manifest["expected_case_ids"])
    if len(collections[0]) != expected:
        raise ValueError("comparison requires every declared scenario attempt, including failed executions")
    fmt_delta = lambda value: "n/a" if value is None else f"{value:+.2f}"
    lines = [
        "# Paired policy comparison", "",
        "Shorter finish times and lower tracking errors are better; higher sustained speed is better. Read signed and absolute COT together: negative signed work is not an efficiency bonus. Review mission success and safety with the raw measurements. These are simulation measurements, not hardware claims.", "",
        "| Scenario | Baseline success | Candidate success | 100 m time delta (s) | Sustained vx delta | Tracking RMS delta | Signed COT delta | Absolute COT delta |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key, base in collections[0].items():
        new = collections[1][key]
        base_scenario = json.loads((baseline / "cases" / base["case_id"] / "scenario.json").read_text())
        new_scenario = json.loads((candidate / "cases" / new["case_id"] / "scenario.json").read_text())
        if base_scenario["scenario"] != new_scenario["scenario"]:
            raise ValueError(f"realized scenario differs for {key}")
        deltas = []
        for field in ("finish_100m_s", "max_sustained_forward_2s_mps", "vx_err_rms", "cot_signed", "cot_abs"):
            a, b = base.get(field), new.get(field)
            deltas.append(f"{float(b) - float(a):+.4f}" if a not in (None, "") and b not in (None, "") else "n/a")
        lines.append(f"| {key[0]} / trial {key[1]} | {base.get('mission_success')} | {new.get('mission_success')} | " + " | ".join(deltas) + " |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    text = compare(args.baseline, args.candidate)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text)
    print(text)


if __name__ == "__main__":
    main()
