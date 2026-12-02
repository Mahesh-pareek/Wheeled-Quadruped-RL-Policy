"""L0a = the holdout stress suite (realism_backtest/backtester/examples/stress_holdout.json), models pointed at
the staged scenes.   python -I make_L0a.py <repo> <out_suite.json>"""
import json, os, sys
repo, out = sys.argv[1:3]
d = os.path.join(repo, "arena_comms/work/scenes/xmls")
s = json.load(open(os.path.join(repo, "realism_backtest/backtester/examples/stress_holdout.json")))
for x in s["scenarios"]:
    x["model"] = os.path.join(d, os.path.basename(x["model"]))
s["name"] = "L0a"
json.dump(s, open(out, "w"), indent=1)
print(f"wrote {out}: {len(s['scenarios'])} scenarios")
