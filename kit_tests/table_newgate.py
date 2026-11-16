"""Same benchmarks as the IDH-vs-K-vs-PR14 table, on the gate-retrained IDH (evaluation only).
27 team dashes (9 seeds x 7.5/8.0/8.5 m/s) + v3 terrain and surface suites, via scripts/stride_rmaid/diagnose.py."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts" / "stride_rmaid")]
import diagnose as d
pol = {"IDH_ng2": ROOT / "kit_tests/policies/IDH_newgate_v2/final.pt"}
d.team_batch("team_newgate", pol, d.OLD_SEEDS + d.NEW_SEEDS, 14)
d.suites(pol, 6)
d.say("table benchmarks finished")
