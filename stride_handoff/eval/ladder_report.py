"""Margins from stability-ladder runs: python ladder_report.py <label=out_dir> ...

Levels are in suite order (increasing severity). Margin = last level survived before
the first failure; each cell shows max tilt per level and X for a failure.
"""
import csv
import json
import sys
from collections import OrderedDict
from pathlib import Path

runs = OrderedDict()
for a in sys.argv[1:]:
    label, _, d = a.partition("=")
    d = Path(d)
    rows = OrderedDict()
    for row in csv.DictReader(open(d / "summary.csv")):
        case = next((d / "cases").glob(row["case_id"]))
        mi = json.load(open(case / "analysis" / "mission_metrics.json"))
        ladder = row["scenario_id"][len("ladder_"):].rsplit("_", 1)[0]
        level = row["scenario_id"].rsplit("_", 1)[1]
        rows.setdefault(ladder, []).append((level, mi["safety_pass"], mi.get("max_tilt_deg") or 0.0,
                                            ",".join(mi.get("failure_reasons") or [])))
    runs[label] = rows

ladders = list(next(iter(runs.values())))
for ladder in ladders:
    levels = [lv for lv, *_ in next(iter(runs.values()))[ladder]]
    print(f"{ladder:11} levels {' '.join(levels)}")
    for label, rows in runs.items():
        cells, margin, broken = [], "none", False
        for lv, safe, tilt, why in rows[ladder]:
            cells.append(f"{'X' if not safe else ''}{tilt:4.0f}")
            if not safe:
                broken = True
            elif not broken:
                margin = lv
        print(f"   {label:14} margin {margin:>5}   tilt/level: {'  '.join(cells)}")
    print()
