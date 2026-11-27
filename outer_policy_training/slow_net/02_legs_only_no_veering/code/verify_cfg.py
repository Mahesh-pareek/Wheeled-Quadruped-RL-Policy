"""Build a run's config from reconstructed code + recorded knobs and diff it against the run's own env.yaml.
usage: verify_cfg.py <code_dir> <env.yaml> <RUN_NAME> [KEY=VAL ...]   (knobs also set as environment variables)
env.yaml is read by line scan (it has !!python tags, so it is never loaded as YAML)."""
import os, re, sys
code, envy, run = sys.argv[1:4]
for kv in sys.argv[4:]:
    k, v = kv.split("=", 1); os.environ[k] = v
os.environ["RUN_NAME"] = run
sys.path[:0] = [code, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))]
import register as r

cfg = r.legs_only_cfg()

# ---- parse env.yaml: rewards -> {name: (func_tail, weight, {scalar params})}
lines = open(envy).read().splitlines()
def section(name):
    i = lines.index(name + ":"); out = []
    for l in lines[i + 1:]:
        if l and not l.startswith(" "): break
        out.append(l)
    return out
rec = {}
cur = None
for l in section("rewards"):
    m = re.match(r"^  (\w+):\s*$", l)
    if m: cur = m.group(1); rec[cur] = {"func": None, "weight": None, "params": {}}; continue
    if cur is None: continue
    m = re.match(r"^    func: !!python/name:(\S+) ''", l)
    if m: rec[cur]["func"] = m.group(1).split(".")[-1]
    m = re.match(r"^    weight: (\S+)", l)
    if m: rec[cur]["weight"] = float(m.group(1))
    m = re.match(r"^      (\w+): (-?[0-9.eE+-]+)\s*$", l)
    if m: rec[cur]["params"][m.group(1)] = float(m.group(2))

bad = 0
mine = {k: v for k, v in cfg.rewards.items()}
for k in sorted(set(rec) | set(mine)):
    if k not in mine: print("ONLY IN env.yaml:", k, rec[k]["weight"]); bad += 1; continue
    if k not in rec:  print("ONLY IN my build:", k, mine[k].weight); bad += 1; continue
    t = mine[k]
    if abs(float(t.weight) - rec[k]["weight"]) > 1e-9: print("WEIGHT", k, "mine", t.weight, "recorded", rec[k]["weight"]); bad += 1
    fn = getattr(t.func, "__name__", str(t.func))
    if rec[k]["func"] and fn != rec[k]["func"]: print("FUNC", k, fn, rec[k]["func"]); bad += 1
    for pk, pv in rec[k]["params"].items():
        mv = (t.params or {}).get(pk)
        if isinstance(mv, (int, float)) and abs(float(mv) - pv) > 1e-9: print("PARAM", k, pk, "mine", mv, "recorded", pv); bad += 1
print(f"rewards: {len(rec)} recorded, {len(mine)} built, {bad} mismatches")

# ---- wheel armature and wheel action scale
txt = "\n".join(lines)
arms = re.findall(r"armature: ([0-9.eE+-]+)", txt)
acts = cfg.scene.entities["robot"].articulation.actuators
mine_arm = [float(a.armature) for a in acts if tuple(a.target_names_expr) == (".*_wheel_joint",)]
print("wheel armature mine:", mine_arm, "| numbers recorded in env.yaml:", sorted(set(arms)))
sc = re.findall(r"Vel_FL:.*?scale:\s*\n\s+\.\*_wheel_joint: ([0-9.eE+-]+)", txt, re.S)
print("wheel action scale mine:", cfg.actions["Vel_FL"].scale, "| recorded:", sc[:1])

# ---- curriculum
cur_rec = re.findall(r"x_min: ([0-9.eE+-]+)|x_max: ([0-9.eE+-]+)|up_thresh: ([0-9.eE+-]+)|down_thresh: ([0-9.eE+-]+)", txt)
print("curriculum mine:", {k: v.params for k, v in cfg.curriculum.items() if k == "speed_levels"})
print("curriculum recorded:", [x for t in cur_rec for x in t if x])
sys.exit(1 if bad else 0)
