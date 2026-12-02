"""One test run: simulate, record every substep, flag events, evaluate, save."""
import gzip
import json
import math
import time
from collections import deque

import numpy as np

import analysis as an
from cases import PAYLOADS, random_parts
from common import DT, LEGS, LIM, POLICY, RES, TERRAINS, band, ground_rot, make_sim


class Noisy:
    """The sensor noise used in training (uniform: gyro 0.2 rad/s, gravity 0.05, joint position 0.01 rad, joint speed
    0.5 rad/s, in observation units), added to the newest frame and kept in the history."""

    def __init__(self, m, scale, seed, wheels):
        import torch
        self.m, self.torch, self.scale, self.h = m, torch, scale, None
        self.g = torch.Generator().manual_seed(seed % (2 ** 31))
        self.terms, s = [], 0
        for width, half in zip((3, 3, 3, 16, 16, 16, 3), (0, 0.05, 0.05, 0.01, 0.025, 0, 0)):
            r = torch.full((width,), float(half))
            if width == 16 and half == 0.01:
                r[list(wheels)] = 0.0
            self.terms.append((s, width, r))
            s += 6 * width

    def reset(self):
        self.h = None
        if hasattr(self.m, "reset"):
            self.m.reset()

    def __call__(self, x):
        torch, y = self.torch, x.clone()
        for s, w, half in self.terms:
            if not float(half.max()):
                continue
            new = x[0, s + 5 * w:s + 6 * w] + self.scale * half * (2 * torch.rand(w, generator=self.g) - 1)
            if self.h is None:
                y[0, s:s + 6 * w] = new.repeat(6)
            else:
                y[0, s:s + 5 * w] = self.h[0, s + w:s + 6 * w]
                y[0, s + 5 * w:s + 6 * w] = new
        self.h = y
        return self.m(y)


def simulate(case):
    import mujoco
    terr = TERRAINS[case["terrain"]]
    sim = make_sim(case["terrain"], PAYLOADS[case["payload"]])
    m, d, bd, bid = sim.model, sim.data, sim.base_dof, sim.base_id
    dts = float(m.opt.timestep)
    dec = sim.decimation
    assert abs(dts * dec - DT) < 1e-9, (dts, dec)
    Rg = ground_rot(terr["slope"])
    nrm = Rg[:, 2]
    # protocol v3 worlds have holes, steps and channels: body height is measured down to the local ground (a ray onto
    # the terrain geoms, group 4) instead of to the plane through the origin
    local = bool(terr.get("v3"))
    ray_grp = np.array([0, 0, 0, 0, 1, 0], np.uint8)
    ray_dir, ray_gid = -nrm.astype(float), np.zeros(1, np.int32)
    jn = list(sim.smod.POLICY_JOINT_NAMES)
    nj = sim.nj
    rng = np.random.default_rng(case["seed"])
    legcols = [j for j, n in enumerate(jn) if "wheel" not in n]
    if case["block"] != "F":
        d.qpos[np.asarray(sim.qpos_idx)[legcols]] += rng.uniform(-0.02, 0.02, len(legcols))
        mujoco.mj_forward(m, d)
    if case["noise"]:
        sim.policy = Noisy(sim.policy, case["noise"], case["seed"], sim.wheel_cols)

    gid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n)   # noqa: E731
    bod = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)   # noqa: E731
    gname = lambda g: (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, int(g)) or f"geom{g}").replace("_collision", "")  # noqa: E731
    hipb = [bod(f"{l}_hip_link") for l in LEGS]
    kneeb = [bod(f"{l}_calf_link") for l in LEGS]
    thigh = [[gid(f"{l}_thigh_collision{i}") for i in (1, 2)] for l in LEGS]
    calf = [[gid(f"{l}_calf_collision{i}") for i in (1, 2, 3)] for l in LEGS]
    assert min(hipb + kneeb + sum(thigh, []) + sum(calf, [])) >= 0
    rg = sim.robot_geom

    def lowest(g):
        """lowest point of a geom above the ground plane through the origin"""
        c = float(d.geom_xpos[g] @ nrm)
        ax = d.geom_xmat[g].reshape(3, 3).T @ nrm
        s = m.geom_size[g]
        if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_BOX:
            return c - float(np.abs(ax) @ s)
        return c - abs(float(ax[2])) * s[1] - s[0] * math.sqrt(max(0.0, 1 - float(ax[2]) ** 2))

    # timeline
    settle = 1.0 + 0.07 * (case["rep"] if case["block"] != "F" else 0)
    if case["block"] == "F":
        parts = random_parts(case["rep"])
        total = settle + sum(p[0] for p in parts)
    else:
        parts = None
        total = settle + case["hold"] + case["brake"]
    nmax = int(round(total / DT))
    nsub = nmax * dec
    S = {k: np.zeros((nsub, w), np.float32) for k, w in (("tau_des", nj), ("tau", nj), ("q", nj), ("dq", nj),
                                                         ("gyro", 3), ("vlin", 3), ("R", 9))}
    for k in ("height", "tilt", "roll", "pitch", "selfhit"):
        S[k] = np.zeros(nsub, np.float32)
    pairs = []
    qidx, didx = np.asarray(sim.qpos_idx), np.asarray(sim.dof_idx)
    st = dict(g=0, push_on=False)

    # latency on the motor commands
    nlat = int(round(case["latency"] / 1000 / dts))
    tq = deque([(-10 ** 9, sim.targets.copy())])
    nsd = int(round(case["sensor_delay"] / 1000 / dts))
    sbuf = deque(maxlen=nsd + 1)
    filt = dict(g=None, v=None)
    push = case.get("push")
    pt = None
    if push:
        pt = (settle + push["t"], settle + push["t"] + 0.1)
    pushdir = np.zeros(3)

    def readings():
        rot = sim.smod._rot_from_quat(d.xquat[bid])
        return ((rot.T @ np.array([0.0, 0.0, -1.0])).astype(np.float32), (rot.T @ d.cvel[bid][:3]).astype(np.float32),
                d.qpos[qidx].astype(np.float32), d.qvel[didx].astype(np.float32))

    def pre(k):
        g = st["g"]
        if nlat:
            if k == 0:
                tq.append((g, sim.targets.copy()))
            while len(tq) > 1 and tq[1][0] <= g - nlat:
                tq.popleft()
            sim.targets[:] = tq[0][1]
        if nsd:
            sbuf.append(readings())
        if case["filt"]:                    # gravity estimate as an attitude filter would give it (kp 0.5)
            R = d.xmat[bid].reshape(3, 3)
            vw = d.qvel[bd:bd + 3].copy()
            a = (vw - filt["v"]) / dts if filt["v"] is not None else np.zeros(3)
            filt["v"] = vw
            fb = R.T @ (a - np.array([0.0, 0.0, -9.81]))
            meas = -fb / max(np.linalg.norm(fb), 1e-6)
            if filt["g"] is None:
                filt["g"] = R.T @ np.array([0.0, 0.0, -1.0])
            gh = filt["g"]
            w = d.qvel[bd + 3:bd + 6]
            gh = gh + dts * (-np.cross(w, gh) + 0.5 * (meas - gh * float(meas @ gh)))
            filt["g"] = gh / np.linalg.norm(gh)
        if push:
            t = g * dts
            on = pt[0] <= t < pt[1]
            if on:
                R = d.xmat[bid].reshape(3, 3)
                if not st["push_on"]:
                    Rr = Rg.T @ R
                    yw = math.atan2(Rr[1, 0], Rr[0, 0])
                    dx, dy = push["dir"]
                    pushdir[:] = Rg @ np.array([math.cos(yw) * dx - math.sin(yw) * dy, math.sin(yw) * dx + math.cos(yw) * dy, 0.0])
                    st["push_on"] = True
                F = push["force"] * pushdir
                p = d.xpos[bid] + R @ np.array(push["point"])
                d.xfrc_applied[bid, :3] = F
                d.xfrc_applied[bid, 3:] = np.cross(p - d.xipos[bid], F)
            elif st["push_on"]:
                d.xfrc_applied[bid] = 0.0
                st["push_on"] = False

    if nlat or nsd or case["filt"] or push:
        sim.pre_substep = pre

    def sensor(pg, av, jp, jv):
        if nsd and len(sbuf) == sbuf.maxlen:
            pg, av, jp, jv = sbuf[0]
        if case["filt"] and filt["g"] is not None:
            pg = filt["g"].astype(np.float32)
        return pg, av, jp, jv

    if nsd or case["filt"]:
        sim.sensor = sensor

    def sub():
        g = st["g"]
        if g >= nsub:
            return
        S["tau_des"][g] = sim.tau_des
        S["tau"][g] = sim.tau_sub
        S["q"][g] = d.qpos[qidx]
        S["dq"][g] = d.qvel[didx]
        S["gyro"][g] = d.qvel[bd + 3:bd + 6]
        S["vlin"][g] = d.qvel[bd:bd + 3]
        R = d.xmat[bid]
        S["R"][g] = R
        n0, n1, n2 = nrm
        r0 = n0 * R[0] + n2 * R[6]
        r1 = n0 * R[1] + n2 * R[7]
        r2 = n0 * R[2] + n2 * R[8]
        p = d.xpos[bid]
        if local:
            dist = mujoco.mj_ray(m, d, p, ray_dir, ray_grp, 1, -1, ray_gid)
            S["height"][g] = dist if dist >= 0 else n0 * p[0] + n1 * p[1] + n2 * p[2]
        else:
            S["height"][g] = n0 * p[0] + n1 * p[1] + n2 * p[2]
        S["tilt"][g] = math.degrees(math.acos(max(-1.0, min(1.0, float(R[8])))))
        S["roll"][g] = math.degrees(math.atan2(r1, r2))
        S["pitch"][g] = math.degrees(math.asin(max(-1.0, min(1.0, float(-r0)))))
        nc = d.ncon
        if nc:
            g1, g2 = d.contact.geom1[:nc], d.contact.geom2[:nc]
            both = rg[g1] & rg[g2]
            if both.any():
                S["selfhit"][g] = 1
                if len(pairs) < 4000:
                    for i in np.flatnonzero(both):
                        pairs.append((g, "|".join(sorted((gname(g1[i]), gname(g2[i]))))))
        st["g"] = g + 1

    keys = ("t", "cmd", "v", "rates", "roll", "pitch", "tilt", "height", "pos", "yaw", "qpos", "q", "dq", "tau", "tau_des",
            "target", "action", "contact", "angle", "side", "clear", "hipdev", "push")
    R_ = {k: [] for k in keys}
    pose = np.asarray(sim.c.cmd_pose, np.float32)
    fell, brake_at, start_xy = None, None, None
    i_cmd = int(round(settle / DT))
    dash = case.get("dash")
    for k in range(nmax):
        t = k * DT
        tc = t - settle
        if tc < 0:
            c = (0.0, 0.0, 0.0)
        elif parts is not None:
            acc = 0.0
            c = parts[-1][1]
            for dur, cc in parts:
                acc += dur
                if tc < acc:
                    c = cc
                    break
        elif dash:
            if start_xy is None:
                start_xy = d.xpos[bid].copy()
            if brake_at is None and (np.linalg.norm(d.xpos[bid] - start_xy) >= dash or tc >= case["hold"]):
                brake_at = t
            c = (0.0, 0.0, 0.0) if brake_at is not None else (min(2.5 * tc, 8.5), 0.0, 0.0)
        else:
            c = case["cmd"] if tc < case["hold"] - 1e-9 else case["after"]
        sim.step(np.array(c, np.float32), pose.copy(), None, on_substep=sub)
        R = d.xmat[bid].reshape(3, 3)
        Rr = Rg.T @ R
        v = R.T @ d.qvel[bd:bd + 3]
        side = np.zeros((4, 2, 3))
        clr = np.zeros((4, 3))
        for L in range(4):
            hip = d.xpos[hipb[L]]
            side[L, 0] = 100 * R.T @ (d.xpos[kneeb[L]] - hip)
            side[L, 1] = 100 * R.T @ (d.geom_xpos[sim.wheel_ids[L]] - hip)
            clr[L] = (min(lowest(x) for x in thigh[L]), float(d.xpos[kneeb[L]] @ nrm), min(lowest(x) for x in calf[L]))
        ang = np.full((4, 2), np.nan)
        if sim.media is not None:
            con = (np.asarray(sim.media.sink) > 0).astype(float)
        else:
            wc = sim.wheel_contact()
            con = np.array([x is not None for x in wc], float)
            for L, x in enumerate(wc):
                if x is not None:
                    ang[L] = x["fore"], x["side"]
        g = st["g"] - 1
        vals = (t, c, v, d.qvel[bd + 3:bd + 6], S["roll"][g], S["pitch"][g], S["tilt"][g], S["height"][g],
                Rg.T @ d.xpos[bid], math.atan2(Rr[1, 0], Rr[0, 0]), d.qpos, d.qpos[qidx], d.qvel[didx], sim.tau_app,
                sim.tau_des, tq[-1][1] if nlat else sim.targets, sim.actions, con, ang, side, clr,
                d.qpos[qidx][[j for j, n in enumerate(jn) if "hip" in n]] - sim.default_q[[j for j, n in enumerate(jn) if "hip" in n]],
                float(st["push_on"] or bool(pt and pt[0] - 0.02 < t <= pt[1])))
        for key, val in zip(keys, vals):
            R_[key].append(np.array(val, float))
        if fell is None and S["tilt"][g] >= LIM["tip"]:
            fell = t
        if fell is not None and t >= fell + 1.0:
            break
        if dash and brake_at is not None and t >= brake_at + case["brake"]:
            break
    n = st["g"]
    S = {k: v[:n] for k, v in S.items()}
    meta = dict(dt_sub=dts, settle=settle, joints=jn, pairs=pairs, brake_at=brake_at, fell=fell,
                mass=float(m.body_mass.sum() - m.body_mass[[b for b in range(m.nbody) if m.body_rootid[b] != m.body_rootid[bid]]].sum()))
    return S, R_, meta, i_cmd


def compact(a, nd):
    a = np.round(np.asarray(a, float), nd)
    if np.isnan(a).any():
        return np.where(np.isnan(a), None, a.astype(object)).tolist()
    return a.tolist()


def run(case, attempt=0, full_cap=100):
    t0 = time.time()
    S, R, meta, i_cmd = simulate(case)
    n = len(R["t"])
    if case["block"] == "G":
        i_brake = int(round(meta["brake_at"] / DT)) if meta["brake_at"] is not None else None
    elif case["block"] == "F":
        i_brake = None
    else:
        i_brake = i_cmd + int(round(case["hold"] / DT))
        if i_brake >= n:
            i_brake = None
    # settled stretch: last 3 s of the held command
    if case["block"] == "F":
        i0, i1 = i_cmd, n
    elif case["block"] == "G":
        i1 = min(n, i_brake or n)
        i0 = max(i_cmd + 100, i1 - 150)
    else:
        i1 = min(n, i_cmd + int(round(case["hold"] / DT)))
        i0 = i_cmd + int(round((case["hold"] - 3.0) / DT))
    settled = i1 - i0 >= 100 and (meta["fell"] is None or meta["fell"] > i1 * DT)
    M = dict(id=case["id"], block=case["block"], terrain=case["terrain"], name=case["name"], cmd=case["cmd"],
             after=case["after"], payload=case["payload"], latency=case["latency"], sensor_delay=case["sensor_delay"],
             noise=case["noise"], filt=case["filt"], push=case["push"], rep=case["rep"], dur=an.rnd(n * DT, 2),
             settle=meta["settle"], mass=an.rnd(meta["mass"]), fell=an.rnd(meta["fell"]), settled=settled)
    M["events"] = an.events(case, S, R, meta)
    M["stability"] = an.stability(case, S, R, meta, i_cmd, i_brake, i0, i1 if settled else i0)
    spec = None
    if settled and case["block"] != "F":
        gait, fc = an.gait_and_cutoff(R, i0, i1)
        M["gait"] = gait
        M["erratic"], spec = an.erratic(S, R, meta, i0, i1, fc)
        M["jerk"] = an.jerk(S, meta, i0, i1)
    if case["block"] == "F":
        M["windows"] = an.windows(S, meta, 20.0)
    M["achieved"] = [an.rnd(np.mean([v[0] for v in R["v"][i0:i1]]) if i1 > i0 else None)]
    eff = np.array([77.42 if "calf" in j else (14.0 if "wheel" in j else 38.71) for j in meta["joints"]])
    M["torque_clip_pct"] = [an.rnd(x, 2) for x in 100 * np.mean(np.abs(S["tau_des"] - S["tau"]) > 0.01 * eff, axis=0)]
    M["top_speed"] = an.rnd(np.max([np.hypot(v[0], v[1]) for v in R["v"]]))
    if case["block"] == "G":
        p = np.array(R["pos"])
        dist = np.linalg.norm(p - p[i_cmd], axis=1)
        hit = np.flatnonzero(dist >= case["dash"] - 0.05)
        M["dash"] = dict(dist=an.rnd(dist.max(), 2), t100=an.rnd((hit[0] - i_cmd) * DT, 2) if hit.size else None)
    # saved data
    (RES / "data").mkdir(parents=True, exist_ok=True)
    nd = dict(t=2, qpos=5, side=2, clear=4, angle=2, pos=4, action=4)
    rec = {k: compact(np.array(v), nd.get(k, 3)) for k, v in R.items()}
    path = RES / "data" / f"run_{case['id']:05d}.a{attempt}.json.gz"
    with gzip.open(path, "wt", compresslevel=5) as f:
        json.dump(dict(case=case, i_cmd=i_cmd, i_brake=i_brake, stretch=[i0, i1], joints=meta["joints"], rec=rec,
                       events=M["events"]), f, separators=(",", ":"))
    M["data"] = f"data/{path.name}"
    if spec is not None:
        (RES / "spec").mkdir(parents=True, exist_ok=True)
        p = RES / "spec" / f"run_{case['id']:05d}.a{attempt}.npz"
        np.savez_compressed(p, **spec)
        M["spec"] = f"spec/{p.name}"
    if meta["fell"] is not None:
        (RES / "full").mkdir(parents=True, exist_ok=True)
        if len(list((RES / "full").glob("*.npz"))) < full_cap:
            np.savez_compressed(RES / "full" / f"run_{case['id']:05d}.a{attempt}.npz", dt=meta["dt_sub"], **S)
    M["wall_s"] = round(time.time() - t0, 2)
    return M
