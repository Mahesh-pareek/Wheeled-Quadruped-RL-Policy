"""Rewrite result JSON files with NaN / Infinity replaced by null (browsers reject NaN in JSON).

    python -m scoring.sanitize [results dir]
Only touches finished runs (those with score.json).
"""
import json
import sys
from pathlib import Path

from .runner import dumps

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "results"
fixed = 0
for score in root.glob("*/*/*/score.json"):
    for f in score.parent.glob("*.json"):
        text = f.read_text()
        if "NaN" not in text and "Infinity" not in text:
            continue
        compact = f.name in ("timeseries.json", "actuator.json", "scene.json")
        f.write_text(dumps(json.loads(text), indent=None if compact else 1))
        fixed += 1
print(f"sanitized {fixed} files")
