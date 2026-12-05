"""Generate the paper's matched S21 ablation rows from abl_extract.py summaries."""

import argparse
import json
from pathlib import Path
from statistics import median


VARIANTS = {
    "base": "Unmodified v6",
    "headhold_off": "No heading hold",
    "headhold_nogate": "No heading-hold release",
    "clamp_off": "No output clamp",
    "tiltfix_off": "No learned tilt",
    "gyrocal_off": "No gyro calibration",
    "riseramp_off": "No start ramp",
    "hyst_narrow": "Narrower switching bands",
    "split_off": "No gallop-band recovery",
    "decel2": "2\\,m/s$^2$ band deceleration",
    "shoveturn_off": "No shove-triggered turn release",
    "loadgate_off": "No load-dependent braking",
    "v5tree": "Three routing changes disabled",
}


def load(path):
    record = json.loads(path.read_text())
    cases = {case["case_id"]: case for case in record["cases"]}
    if len(cases) != 21 or len(record["cases"]) != 21:
        raise ValueError(f"{path} does not contain 21 distinct cases")
    return record, cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summaries", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--preset", default="real", choices=("real", "hard"))
    parser.add_argument("--seed", default=42, type=int)
    args = parser.parse_args()

    suffix = f"__{args.preset}_s{args.seed}.json"
    baseline, base_cases = load(args.summaries / f"base{suffix}")
    flat_id = next(key for key in base_cases if key.startswith("0001_"))
    comparison_fields = ("code_revision", "base_seed", "execution_options")
    rows = []
    for variant, label in VARIANTS.items():
        path = args.summaries / f"{variant}{suffix}"
        if not path.is_file():
            continue
        record, cases = load(path)
        if set(cases) != set(base_cases) or any(
            record[key] != baseline[key] for key in comparison_fields
        ):
            raise ValueError(f"{path} does not match the baseline protocol")
        paired_differences = []
        for key, case in cases.items():
            control = base_cases[key]
            if (case["safety_pass"] and control["safety_pass"]
                    and case["cot_abs"] is not None and control["cot_abs"] is not None):
                paired_differences.append(case["cot_abs"] - control["cot_abs"])
        safe = sum(case["safety_pass"] for case in cases.values())
        delta = "--"
        if variant != "base" and paired_differences:
            difference = median(paired_differences)
            delta = f"{difference:+.3f}" if abs(difference) >= 0.0005 else "0.000"
        dash = cases[flat_id]["finish_100m_s"]
        dash_str = f"{dash:.2f}" if dash is not None else "--"
        rows.append(
            f"{label} & {safe}/21 & {len(paired_differences)} & {delta} & {dash_str} \\\\"
        )
    args.output.write_text("\\newcommand{\\AblationRows}{%\n" + "\n".join(rows) + "\n}\n")


if __name__ == "__main__":
    main()
