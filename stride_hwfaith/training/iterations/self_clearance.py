"""1.5 cm self-clearance: batched gap between robot parts, as a training penalty.

Pairs are the backtester's (scripts/_contacts.py SelfContactProbe.clear_pairs): every thigh / calf /
wheel collision geom of one leg against those of every other leg, plus the 5 trunk boxes against every
calf and wheel geom. The backtester measures them with mj_geomDistance; here they are computed on
the GPU from the geom poses, with the shapes approximated as:

  thigh boxes     capsule, axis = local z, half-length = box hz, radius 0.015 (box is 0.015 x 0.010)
  calf cylinders  capsule, axis = local z, half-length = cylinder h, radius 0.015 (encloses the cylinder)
  wheel cylinder  exact solid cylinder (radius 0.086, half-width 0.027)
  trunk boxes     exact boxes

seg-seg is closed form; seg-disc and seg-box minimise a convex distance along the segment with a
golden-section search; disc-disc and disc-box sample rims (24 points) plus box edges.
`check_self_clearance.py` compares the result with mj_geomDistance on random poses.

Knobs (all off unless XTC_W is set):
  XTC_W      weight of self_clearance (e.g. -1.0)
  XTC_D0     gap the penalty starts at [m], default 0.020 (1.5 cm + 0.5 cm for approximation error)
  XTC_SCALE  gap per unit of penalty [m], default 0.010
  XTC_CAP    per-pair cap, default 3.0
  XTC_EVERY  recompute the gaps every N policy steps (default 2 = 40 ms; the backtester samples every
             16 physics steps = 80 ms) and reuse them in between, to keep the GPU cost down
The term is  sum over pairs of clamp((XTC_D0 - gap) / XTC_SCALE, 0, XTC_CAP).
XTC_W_ST   weight of spike_thigh_clearance (e.g. -1.0): the same penalty on the 4 trunk corner boxes
           ("spikes") against every thigh geom (32 pairs, not in the backtester's clearance list). The
           arena's most common self-collision for the gallop chain is spike|thigh contact, which no
           other term covers. Off unless set; uses XTC_D0/SCALE/CAP/EVERY.
XTC_W_SS   weight of same_side_clearance (e.g. -2.0): the same penalty on front vs rear calf / wheel geoms of
           one side (FL|RL, FR|RR: 32 pairs). riskfix R11: the front wheel strikes the same-side rear wheel
           on a 10 cm curb. Starts at XTC_D0_SS (default 0.05 m) so it acts before contact.
A second term, self_gap_violation (weight XTC_W_VIOL, default -0.1), is 1 on steps whose smallest
gap is under 1.5 cm, so the training log shows how often the rule is broken.
"""

import math
import os

import torch

E = os.environ.get
W = float(E("XTC_W", "0"))
D0 = float(E("XTC_D0", "0.020"))
SCALE = float(E("XTC_SCALE", "0.010"))
CAP = float(E("XTC_CAP", "3.0"))
W_VIOL = float(E("XTC_W_VIOL", "-0.1"))
EVERY = int(E("XTC_EVERY", "2"))
W_ST = float(E("XTC_W_ST", "0"))
W_SS = float(E("XTC_W_SS", "0"))
D0_SS = float(E("XTC_D0_SS", "0.05"))
RULE = 0.015

LEGS = ("FL", "FR", "RL", "RR")
# name suffix -> (kind, half-length or None, radius)
LEG_GEOMS = {
    "thigh_collision1": ("seg", 0.075, 0.015),
    "thigh_collision2": ("seg", 0.045, 0.015),
    "calf_collision1": ("seg", 0.020, 0.015),
    "calf_collision2": ("seg", 0.080, 0.015),
    "calf_collision3": ("seg", 0.030, 0.015),
    "wheel_collision": ("disc", 0.086, 0.0),  # solid cylinder, half-width HW
}
TRUNK = {
    "trunk_collision": (0.1781, 0.10, 0.057),
    "trunk_front_left_collision": (0.01, 0.015, 0.025),
    "trunk_front_right_collision": (0.01, 0.015, 0.025),
    "trunk_rear_left_collision": (0.01, 0.015, 0.025),
    "trunk_rear_right_collision": (0.01, 0.015, 0.025),
}
LOWER = ("calf_collision1", "calf_collision2", "calf_collision3", "wheel_collision")
HW = 0.027  # wheel half-width
GOLD = (math.sqrt(5) - 1) / 2
K_RIM = 24


def pair_names():
    """(name_a, name_b) list in the backtester's order: cross-leg pairs, then trunk vs lower."""
    out = []
    for i, la in enumerate(LEGS):
        for lb in LEGS[i + 1:]:
            out += [(f"{la}_{a}", f"{lb}_{b}") for a in LEG_GEOMS for b in LEG_GEOMS]
    out += [(t, f"{leg}_{g}") for t in TRUNK for leg in LEGS for g in LOWER]
    return out


SPIKES = ("trunk_front_left_collision", "trunk_front_right_collision",
          "trunk_rear_left_collision", "trunk_rear_right_collision")


def spike_thigh_pairs():
    return [(t, f"{leg}_{g}") for t in SPIKES for leg in LEGS for g in ("thigh_collision1", "thigh_collision2")]


def same_side_pairs():
    return [(f"{f}_{a}", f"{r}_{b}") for f, r in (("FL", "RL"), ("FR", "RR")) for a in LOWER for b in LOWER]


# ---------------------------------------------------------------- primitives (batched, last dim 3)

def _dot(a, b):
    return (a * b).sum(-1)


def seg_seg(p1, q1, p2, q2):
    """Distance between segments p1q1 and p2q2 (Ericson 5.1.9), batched."""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = _dot(d1, d1), _dot(d2, d2), _dot(d2, r)
    c, b = _dot(d1, r), _dot(d1, d2)
    den = (a * e - b * b).clamp(min=1e-12)
    s = ((b * f - c * e) / den).clamp(0, 1)
    t = (b * s + f) / e.clamp(min=1e-12)
    s = torch.where(t < 0, (-c / a.clamp(min=1e-12)).clamp(0, 1), s)
    s = torch.where(t > 1, ((b - c) / a.clamp(min=1e-12)).clamp(0, 1), s)
    t = t.clamp(0, 1)
    return torch.linalg.vector_norm(p1 + d1 * s[..., None] - (p2 + d2 * t[..., None]), dim=-1)


def pt_disc(p, c, n, R):
    """Distance from points p to the flat disc (centre c, unit normal n, radius R)."""
    v = p - c
    t = _dot(v, n)
    rho = torch.linalg.vector_norm(v - t[..., None] * n, dim=-1)
    return torch.sqrt(t * t + (rho - R).clamp(min=0) ** 2)


def pt_cyl(p, c, n, R, hw=HW):
    """Distance from points p to the solid cylinder (centre c, unit axis n, radius R, half-width hw)."""
    v = p - c
    t = _dot(v, n)
    rho = torch.linalg.vector_norm(v - t[..., None] * n, dim=-1)
    return torch.sqrt((t.abs() - hw).clamp(min=0) ** 2 + (rho - R).clamp(min=0) ** 2)


def wheel_pts(c, n, R, hw=HW):
    """Points on the wheel's two rim edges and tread centre line: [..., 3K, 3]."""
    return torch.cat([rim(c - n * hw, n, R), rim(c, n, R), rim(c + n * hw, n, R)], dim=-2)


def pt_box(p, c, Rm, h):
    """Distance from points p to the box (centre c, rotation Rm [..,3,3] columns = axes, half sizes h)."""
    v = ((p - c)[..., None, :] @ Rm)[..., 0, :]  # R^T (p - c), as a row vector
    return torch.linalg.vector_norm((v.abs() - h).clamp(min=0), dim=-1)


def seg_min(f, p, q, iters=12):
    """min over s in [0,1] of the convex f(p + s (q - p)), golden-section search."""
    lo = torch.zeros(p.shape[:-1], device=p.device, dtype=p.dtype)
    hi = torch.ones_like(lo)
    d = q - p
    x1, x2 = hi - GOLD * (hi - lo), lo + GOLD * (hi - lo)
    f1, f2 = f(p + d * x1[..., None]), f(p + d * x2[..., None])
    for _ in range(iters):
        left = f1 < f2
        hi = torch.where(left, x2, hi)
        lo = torch.where(left, lo, x1)
        x2n = torch.where(left, x1, lo + GOLD * (hi - lo))
        x1n = torch.where(left, hi - GOLD * (hi - lo), x2)
        f2n = torch.where(left, f1, f(p + d * x2n[..., None]))
        f1n = torch.where(left, f(p + d * x1n[..., None]), f2)
        x1, x2, f1, f2 = x1n, x2n, f1n, f2n
    return torch.minimum(torch.minimum(f1, f2), torch.minimum(f(p), f(q)))


def rim(c, n, R, k=K_RIM):
    """k points on the circle (centre c, normal n, radius R): [..., k, 3]."""
    ref = torch.where((n[..., 0:1].abs() < 0.9), torch.tensor([1.0, 0, 0], device=n.device, dtype=n.dtype),
                      torch.tensor([0, 1.0, 0], device=n.device, dtype=n.dtype))
    u = torch.linalg.cross(n, ref)
    u = u / torch.linalg.vector_norm(u, dim=-1, keepdim=True)
    w = torch.linalg.cross(n, u)
    ang = torch.arange(k, device=c.device, dtype=c.dtype) * (2 * math.pi / k)
    return (c[..., None, :] + R * (torch.cos(ang)[:, None] * u[..., None, :]
                                   + torch.sin(ang)[:, None] * w[..., None, :]))


BOX_EDGES = [((-1, -1, -1), (1, -1, -1)), ((-1, 1, -1), (1, 1, -1)), ((-1, -1, 1), (1, -1, 1)),
             ((-1, 1, 1), (1, 1, 1)), ((-1, -1, -1), (-1, 1, -1)), ((1, -1, -1), (1, 1, -1)),
             ((-1, -1, 1), (-1, 1, 1)), ((1, -1, 1), (1, 1, 1)), ((-1, -1, -1), (-1, -1, 1)),
             ((1, -1, -1), (1, -1, 1)), ((-1, 1, -1), (-1, 1, 1)), ((1, 1, -1), (1, 1, 1))]


# ---------------------------------------------------------------- all pairs

class Clearance:
    """Precomputes the pair index lists for one geom-name ordering; `gaps(pos, mat)` -> [N, P]."""

    def __init__(self, names, device="cpu", dtype=torch.float32, pairs=None):
        idx = {n: i for i, n in enumerate(names)}
        self.pairs = pair_names() if pairs is None else pairs
        self.P = len(self.pairs)
        kinds = {}
        for leg in LEGS:
            for g, spec in LEG_GEOMS.items():
                kinds[f"{leg}_{g}"] = spec
        for t, h in TRUNK.items():
            kinds[t] = ("box", h, 0.0)
        self.groups = {}
        for j, (a, b) in enumerate(self.pairs):
            ka, kb = kinds[a][0], kinds[b][0]
            if (ka, kb) in (("disc", "seg"), ("box", "seg"), ("box", "disc")):
                a, b, ka, kb = b, a, kb, ka
            key = f"{ka}_{kb}"
            G = self.groups.setdefault(key, {"col": [], "a": [], "b": [], "pa": [], "pb": [], "ra": [], "rb": []})
            G["col"].append(j)
            G["a"].append(idx[a]); G["b"].append(idx[b])
            sa, sb = kinds[a], kinds[b]
            G["pa"].append(sa[1] if ka == "box" else (sa[1], 0, 0)); G["ra"].append(sa[2])
            G["pb"].append(sb[1] if kb == "box" else (sb[1], 0, 0)); G["rb"].append(sb[2])
        t = torch.linspace(0, 1, 9, dtype=dtype)[1:-1]
        pts = [torch.tensor(v, dtype=dtype) for v in {e for edge in BOX_EDGES for e in edge}]
        for e0, e1 in BOX_EDGES:
            e0, e1 = torch.tensor(e0, dtype=dtype), torch.tensor(e1, dtype=dtype)
            pts += list(e0 + (e1 - e0) * t[:, None])
        self.box_pts = torch.stack(pts).to(device)  # [8 + 12*7, 3] in units of the half sizes
        for G in self.groups.values():
            G["col"] = torch.tensor(G["col"], device=device)
            G["a"] = torch.tensor(G["a"], device=device)
            G["b"] = torch.tensor(G["b"], device=device)
            for k in ("pa", "pb"):
                G[k] = torch.tensor(G[k], device=device, dtype=dtype)
            for k in ("ra", "rb"):
                G[k] = torch.tensor(G[k], device=device, dtype=dtype)

    def gaps(self, pos, mat):
        """pos [N, G, 3], mat [N, G, 3, 3] (geom_xmat) -> gaps [N, P] in metres (negative = overlap)."""
        N = pos.shape[0]
        out = torch.empty(N, self.P, device=pos.device, dtype=pos.dtype)
        for key, G in self.groups.items():
            ca, cb = pos[:, G["a"]], pos[:, G["b"]]
            Ra, Rb = mat[:, G["a"]], mat[:, G["b"]]
            za, zb = Ra[..., :, 2], Rb[..., :, 2]  # local z axis in world
            ha, hb = G["pa"][:, 0], G["pb"][:, 0]
            if key == "seg_seg":
                d = seg_seg(ca - za * ha[:, None], ca + za * ha[:, None], cb - zb * hb[:, None], cb + zb * hb[:, None])
            elif key == "seg_disc":
                d = seg_min(lambda x: pt_cyl(x, cb, zb, hb), ca - za * ha[:, None], ca + za * ha[:, None])
            elif key == "disc_disc":
                ra_pts = wheel_pts(ca, za, ha[:, None, None])
                rb_pts = wheel_pts(cb, zb, hb[:, None, None])
                d = torch.minimum(pt_cyl(ra_pts, cb[..., None, :], zb[..., None, :], hb[:, None]).amin(-1),
                                  pt_cyl(rb_pts, ca[..., None, :], za[..., None, :], ha[:, None]).amin(-1))
            elif key == "seg_box":
                hbox = G["pb"]
                d = seg_min(lambda x: pt_box(x, cb, Rb, hbox), ca - za * ha[:, None], ca + za * ha[:, None])
            elif key == "disc_box":
                hbox = G["pb"]
                rp = wheel_pts(ca, za, ha[:, None, None])
                d = pt_box(rp, cb[..., None, :], Rb[..., None, :, :], hbox[:, None, :]).amin(-1)
                # box surface points (vertices + 7 per edge) against the exact cylinder, one batched op
                bp = (hbox[:, None, :] * self.box_pts) @ Rb.transpose(-1, -2) + cb[..., None, :]
                d = torch.minimum(d, pt_cyl(bp, ca[..., None, :], za[..., None, :], ha[:, None]).amin(-1))
            else:
                raise KeyError(key)
            out[:, G["col"]] = d - G["ra"] - G["rb"]
        return out


# ---------------------------------------------------------------- reward terms

def _gaps(env, attr="_xtc", pairs_fn=None):
    robot = env.scene["robot"]
    st = getattr(env, attr, None)
    if st is None:
        pairs = (pairs_fn or pair_names)()
        names = sorted({n for p in pairs for n in p})
        ids, found = robot.find_geoms(names, preserve_order=True)
        short = [f.split("/")[-1] for f in found]
        assert short == names, (short, names)
        gid = robot.indexing.geom_ids[torch.as_tensor(ids, device=env.device)]
        st = {"gid": gid, "clr": Clearance(names, device=env.device, pairs=pairs), "step": -1, "g": None}
        setattr(env, attr, st)
    if st["g"] is None or (st["step"] != env.common_step_counter and env.common_step_counter % EVERY == 0):
        d = env.sim.data
        pos = d.geom_xpos[:, st["gid"]]
        mat = d.geom_xmat[:, st["gid"]].reshape(pos.shape[0], -1, 3, 3)
        st["g"] = st["clr"].gaps(pos, mat)
        st["step"] = env.common_step_counter
    return st["g"]


def self_clearance(env, d0=D0, scale=SCALE, cap=CAP):
    g = _gaps(env)
    return ((d0 - g) / scale).clamp(min=0.0, max=cap).sum(-1)


def spike_thigh_clearance(env, d0=D0, scale=SCALE, cap=CAP):
    g = _gaps(env, "_xtcst", spike_thigh_pairs)
    return ((d0 - g) / scale).clamp(min=0.0, max=cap).sum(-1)


def same_side_clearance(env, d0=D0_SS, scale=SCALE, cap=CAP):
    g = _gaps(env, "_xtcss", same_side_pairs)
    return ((d0 - g) / scale).clamp(min=0.0, max=cap).sum(-1)


def self_gap_violation(env):
    return (_gaps(env).amin(-1) < RULE).float()


def apply(cfg, play: bool = False):
    if play or not (W or W_ST or W_SS):
        return cfg
    from mjlab.managers import RewardTermCfg
    if W_ST:
        cfg.rewards["spike_thigh_clearance"] = RewardTermCfg(func=spike_thigh_clearance, weight=W_ST, params={})
    if W_SS:
        cfg.rewards["same_side_clearance"] = RewardTermCfg(func=same_side_clearance, weight=W_SS, params={})
    if not W:
        return cfg
    cfg.rewards["self_clearance"] = RewardTermCfg(func=self_clearance, weight=W, params={})
    if W_VIOL:
        cfg.rewards["self_gap_violation"] = RewardTermCfg(func=self_gap_violation, weight=W_VIOL, params={})
    return cfg
