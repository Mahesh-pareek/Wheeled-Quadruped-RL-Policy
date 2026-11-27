"""Write the supply-voltage-sag twin of a level: every scenario gets randomize.voltage_scale [lo, hi].

    python -I make_voltage.py L1 L2 L3 L4mid L5mid L6        # -> L1v.suite.json ... L6v.suite.json

voltage_scale scales each DC motor's stall torque AND no-load speed (battery sag); the driver's continuous
current cap does not change. At 0.85 a wheel spinning at 40 rad/s can only brake. Everything else in the
scenario is unchanged, so a <level>v result differs from <level> by the sag alone. Stress mode draws one value per
run; nominal mode ignores randomize (dash suites have no v twin).
"""
import argparse
import copy
import json
import os

p = argparse.ArgumentParser()
p.add_argument("levels", nargs="+")
p.add_argument("--low", type=float, default=0.85)
p.add_argument("--high", type=float, default=1.0)
a = p.parse_args()
here = os.path.dirname(os.path.abspath(__file__))
for lev in a.levels:
    d = json.load(open(os.path.join(here, f"{lev}.suite.json")))
    out = copy.deepcopy(d)
    out["name"] = f"{d.get('name', lev)} + supply-voltage sag {a.low:g}-{a.high:g}"
    for s in out["scenarios"]:
        s.setdefault("randomize", {})["voltage_scale"] = [a.low, a.high]
    path = os.path.join(here, f"{lev}v.suite.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=4)
        f.write("\n")
    print(f"wrote {path}: {len(out['scenarios'])} scenarios")
