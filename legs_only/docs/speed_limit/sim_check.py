"""Sanity check of the speed-limit argument with a tiny friction model.

Model (exactly the assumptions of the proof): the robot is one lump of mass M on flat
ground, moving forward.  A wheel touches the ground part of the time.  The controller may
set the wheel-rim speed R in [-v, v] and the leg sweep s in [-s_max, s_max] to ANYTHING,
as often as it likes (random, or the nastiest choice).  The bottom of the wheel slides over
the ground at c = V - s - R.  Coulomb friction: it always resists sliding (kinetic, mu*N),
and when c = 0 the wheel grips (stuck, V = s + R).  Contact switches on and off at random.

If the proof is right, V can never exceed V* = v + s_max, whatever is chosen.
"""
import json, os
OUT = os.environ.get("SPEEDLIMIT_OUT", ".")   # where sim.npz, tip.json and the figures live
import numpy as np

v, s_max = 3.440, 11.063
Vstar = v + s_max
mu, g, dt, T = 0.6, 9.81, 1e-3, 20.0
a_fric = mu * g

def step_friction(V, s, R, contact):
    """advance V by one step under Coulomb sliding friction; returns new V"""
    if not contact:
        return V                                   # flight / swing: nothing pushes
    c = V - s - R                                  # speed of wheel bottom over the ground
    if abs(c) <= 1e-12:
        return V                                   # gripping
    dV = -np.sign(c) * a_fric * dt                 # friction resists the sliding
    Vn = V + dV
    if np.sign(Vn - s - R) != np.sign(c):          # would cross c = 0 -> it sticks instead
        return s + R
    return Vn

def run(policy, rng):
    V, Vmax, traj = 0.0, 0.0, []
    s = R = 0.0
    contact = True
    n = int(T / dt)
    for k in range(n):
        if k % 50 == 0:                            # controller may change its mind every 50 ms
            s, R, contact = policy(V, rng)
        V = step_friction(V, s, R, contact)
        Vmax = max(Vmax, V)
        if k % 200 == 0:
            traj.append(V)
    return Vmax, np.array(traj)

def adversary(V, rng):          # push as hard as possible, wheel always on the ground
    return s_max, v, True

def random_policy(V, rng):      # anything at all, including pushing the wrong way
    return rng.uniform(-s_max, s_max), rng.uniform(-v, v), rng.random() < 0.7

def random_extreme(V, rng):     # only the extreme settings, contact on/off at random
    return rng.choice([-s_max, s_max]), rng.choice([-v, v]), rng.random() < 0.7

rng = np.random.default_rng(0)
vm_adv, tr_adv = run(adversary, rng)
results = {"Vstar": Vstar, "adversary_max": vm_adv}
runs = {"random": [], "extreme": []}
trajs = {"random": [], "extreme": []}
for name, pol in (("random", random_policy), ("extreme", random_extreme)):
    for i in range(1500):
        vm, tr = run(pol, rng)
        runs[name].append(vm)
        if i < 4: trajs[name].append(tr)
    results[name + "_max"] = float(max(runs[name]))
    results[name + "_n"] = len(runs[name])
results["violations"] = int(sum(m > Vstar + 1e-9 for m in runs["random"] + runs["extreme"] + [vm_adv]))
print(json.dumps(results, indent=1))
np.savez(os.path.join(OUT, "sim.npz"), adv=tr_adv, rnd=np.array(trajs["random"]),
         ext=np.array(trajs["extreme"]), dt=dt * 200, Vstar=Vstar)
json.dump(results, open(os.path.join(OUT, "sim.json"), "w"))
