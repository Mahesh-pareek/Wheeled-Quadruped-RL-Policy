"""final.pt as a branch-free, stateless function: step(obs, state, reset) -> (action, state').

Every constant, weight and setting is read from the TorchScript final.pt itself; nothing here is retrained or re-tuned.
The code mirrors policy/blocks.py and the nets' own wrappers line by line, with three mechanical changes:
  * every Python `if` on a runtime value becomes torch.where over both outcomes (all branches are computed);
  * every buffer the TorchScript tree mutates in place is a named entry of `state` (key = its buffer path in final.pt),
    passed in and returned;
  * the TorchScript scalar logic runs in Python floats (IEEE double) after .item() / .tolist(); here it runs in float64
    tensors, and where the original writes a double into a float32 buffer or uses one as a scalar on a float32 tensor,
    the value is cast to float32 at the same point. Tensor maths stays float32 exactly as in the original.
Nets the TorchScript tree skips on a step (Lazy* wrappers: filter tick only) are run here too; their filter state is
taken from the original's tick path (double) or forward path (float32) by the same condition the tree uses, and their
output is only used where the tree uses it. So the action and every state value can be compared 1:1 with final.pt.
"""
from typing import Dict, List, Tuple

import torch
import torch.nn.functional as Fn
from torch import nn
from torch.overrides import TorchFunctionMode

f32, f64 = torch.float32, torch.float64
H = 6
CMD_COLS = list(range(0, 18, 3))      # forward command, 6 frames
TURN_COLS = list(range(2, 18, 3))     # turn command, 6 frames

# mutable buffers per block type (everything else in final.pt is a constant; `need` is a per-step signal, an argument here)
STATE_BUFS = {
    "Clamp": ["hist"], "RiseRamp": ["hist", "held", "started"], "TiltFix": ["ring", "fresh"],
    "GyroCal": ["bias", "n", "tilt_e"], "Unstick": ["slow", "phase", "t", "free", "w", "events"],
    "HeadHold": ["gw", "gcnt", "u_last", "psi", "y"],
    "SpeedBands": ["shold", "rmem", "slope", "scnt", "spf", "turn", "ti", "tcnt", "s", "sel", "w", "started"],
    "BrakeRamp": ["rampon", "hist", "started"], "SlowOrStride": ["sel", "smem", "started", "w_last"],
    "SlowNet": ["u", "cnt", "started", "lat"], "StrideRetry": ["prev_cmd", "supp", "calm_lock", "retries"],
    "StrideV3": ["st"], "EulerHeading": ["i", "e", "fh", "started"], "HeadingWrapper": ["i", "e", "fh", "started"],
    "HeadingActor": ["integral", "filtered", "feature_history", "started"], "TiltEstimator": ["hx"],
}
KEEP_ON_RESET = ("bias", "n", "tilt_e")   # GyroCal: the bias belongs to the sensor and survives reset()


_ARITH = {"__add__", "__radd__", "__sub__", "__rsub__", "__mul__", "__rmul__", "__truediv__", "__rtruediv__",
          "__lt__", "__le__", "__gt__", "__ge__", "__eq__", "__ne__", "add", "sub", "rsub", "mul", "div", "true_divide",
          "lt", "le", "gt", "ge", "eq", "ne", "maximum", "minimum", "where"}


class F64Scalars(TorchFunctionMode):
    """Python numbers meeting a float64 tensor in arithmetic or a comparison become exact float64 tensors. The ONNX
    exporters write a bare Python float as a float32 constant cast to double (0.3 -> 0.30000001), which moves every
    threshold of the double-precision scalar logic; a float64 tensor constant is stored exactly. Same values in eager."""

    def __torch_function__(self, func, types, args=(), kwargs=None):
        kwargs = kwargs or {}
        if getattr(func, "__name__", "") in _ARITH and any(
                isinstance(v, torch.Tensor) and v.dtype == torch.float64 for v in list(args) + list(kwargs.values())):
            conv = lambda v: torch.tensor(float(v), dtype=torch.float64) \
                if (isinstance(v, (float, int)) and not isinstance(v, bool)) else v
            args = tuple(conv(v) for v in args)
            kwargs = {k: conv(v) for k, v in kwargs.items()}
        return func(*args, **kwargs)


def D(t):
    return t.to(f64)


def F(t):
    return t.to(f32)


def W(c, a, b):
    return torch.where(c, a, b)


def c64(v: float):
    return torch.tensor(float(v), dtype=f64)


def _t(v):
    return v if torch.is_tensor(v) else c64(v)


# TorchScript's scalar min/max (measured): binary max(a, b) = a > b ? a : b, min(a, b) = a < b ? a : b; the list forms
# max([..]) / min([..]) keep the first element and replace it only by a strictly larger / smaller one. Both differ from
# torch.maximum / torch.minimum on NaN, so the double-precision scalar logic uses these.
def bmax(a, b):
    a, b = _t(a), _t(b)
    return W(a > b, a, b)


def bmin(a, b):
    a, b = _t(a), _t(b)
    return W(a < b, a, b)


def lmax(*xs):
    r = _t(xs[0])
    for x in xs[1:]:
        x = _t(x)
        r = W(x > r, x, r)
    return r


def lmin(*xs):
    r = _t(xs[0])
    for x in xs[1:]:
        x = _t(x)
        r = W(x < r, x, r)
    return r


def bclamp(x, lo, hi):
    """Python min(max(x, lo), hi) in TorchScript."""
    return bmin(bmax(x, lo), hi)


def put(x: torch.Tensor, cols: List[int], vals: torch.Tensor) -> torch.Tensor:
    """x[0, cols] = vals (vals: len(cols) values or one), as Gather + Where (no in-place write)."""
    n = x.shape[1]
    mask = torch.zeros(1, n, dtype=torch.bool)
    idx = torch.zeros(n, dtype=torch.long)
    for k, c in enumerate(cols):
        mask[0, c] = True
        idx[c] = k
    v = vals.reshape(-1)
    if v.numel() == 1:
        v = v.expand(len(cols))
    return torch.where(mask, v[idx].reshape(1, n), x)


def cap_cols(x: torch.Tensor, cols: List[int], hi=None, lo=None) -> torch.Tensor:
    """x[:, cols].clamp_(min=lo, max=hi) with float32 bounds."""
    v = x[0, cols]
    if hi is not None:
        v = torch.minimum(v, hi.reshape(1) if torch.is_tensor(hi) else torch.tensor([hi], dtype=f32))
    if lo is not None:
        v = torch.maximum(v, lo.reshape(1) if torch.is_tensor(lo) else torch.tensor([lo], dtype=f32))
    return put(x, cols, v)


def atan2_d(a, b):
    """atan2 in float64 from ops ONNX Runtime has in double: float32 atan2, then two Newton steps on
    r(y) = b sin y - a cos y (double sin / cos). Matches libm to about one double ulp."""
    y = torch.atan2(F(a), F(b)).to(f64)
    for _ in range(2):
        s, c = torch.sin(y), torch.cos(y)
        den = b * c + a * s
        y = W(den != 0.0, y - (b * s - a * c) / den, y)
    return y


def asin_d(z):
    """asin in float64: float32 asin, then two Newton steps on sin(y) = z (cos(y) > 0 inside (-pi/2, pi/2))."""
    y = torch.asin(F(z)).to(f64)
    for _ in range(2):
        c = torch.cos(y)
        y = W(c > 1e-12, y - (torch.sin(y) - z) / c, y)
    return y


def frames_const(x: torch.Tensor, off: int, width: int) -> torch.Tensor:
    """All 6 frames of a term equal the newest (the simulator's history backfill at episode start)."""
    b = x[0, off:off + H * width].reshape(H, width)
    return torch.all(b == b[-1:])


def backfilled(x):
    return frames_const(x, 54, 16)


def all7_const(x):
    off, r = 0, None
    for w in [3, 3, 3, 16, 16, 16, 3]:
        c = frames_const(x, off, w)
        r = c if r is None else (r & c)
        off += H * w
    return r


class Seq(nn.Module):
    """Linear/ELU stack rebuilt from a TorchScript MLP or Sequential (weights shared, not copied)."""

    def __init__(self, ts):
        super().__init__()
        layers = []
        for c in ts.children():
            if c.original_name == "Linear":
                lin = nn.Linear(c.weight.shape[1], c.weight.shape[0])
                lin.weight, lin.bias = nn.Parameter(c.weight.detach()), nn.Parameter(c.bias.detach())
                layers.append(lin)
            elif c.original_name == "ELU":
                layers.append(nn.ELU(alpha=float(getattr(c, "alpha", 1.0))))
            else:
                raise ValueError(c.original_name)
        self.layers = nn.ModuleList(layers)

    def forward(self, x):
        for l in self.layers:
            x = l(x)
        return x


class Head(nn.Module):
    """The part of one net after its heading filter: MLP (+ mirrored pass), then the output clamp. A registered module
    (constants as buffers) so it can sit inside torch.cond, which ONNX exports as an If node: like final.pt's Lazy
    wrappers, the MLP only runs on steps where its output is used."""

    def __init__(self, mlp: Seq, perm=None, alpha: float = 0.0, lo=None, hi=None):
        super().__init__()
        self.mlp = mlp
        self.alpha = float(alpha)
        self.mirror = perm is not None and self.alpha != 0.0
        if self.mirror:
            op, osign, ap, asign = perm
            self.register_buffer("op", op.clone()); self.register_buffer("osign", osign.clone())
            self.register_buffer("ap", ap.clone()); self.register_buffer("asign", asign.clone())
        self.clamp = lo is not None
        if self.clamp:
            self.register_buffer("lo", lo.clone()); self.register_buffer("hi", hi.clone())

    def forward(self, inp):
        a = self.mlp(inp)
        if self.mirror:
            am = self.mlp(inp[:, self.op] * self.osign)[:, self.ap] * self.asign
            a = a * (1.0 - self.alpha) + am * self.alpha
        if self.clamp:
            a = torch.maximum(torch.minimum(a, self.hi), self.lo)
        return a


class TreeFn(nn.Module):
    def __init__(self, ts):
        super().__init__()
        object.__setattr__(self, "ts", ts)   # not a registered submodule: its tensors are traced as constants
        for p in ts.parameters():
            p.requires_grad_(False)
        self.cache: Dict[Tuple[int, tuple], Seq] = {}
        self.mlps = nn.ModuleDict()
        # state layout
        keys = []
        for name, mod in ts.named_modules():
            on = mod.original_name
            if on in STATE_BUFS and not (on == "Clamp" and name != ""):
                for b in STATE_BUFS[on]:
                    keys.append(f"{name}.{b}" if name else b)
        self.keys = keys
        bufs = dict(ts.named_buffers())
        self.shapes = {k: tuple(bufs[k].shape) for k in keys}
        self.init_state = {k: bufs[k].detach().clone() for k in keys}   # final.pt's state as loaded (before reset)
        # every Linear/ELU stack, built once here (a net loaded twice in final.pt shares one copy, as its weights do)
        self.by_path: Dict[str, str] = {}
        for name, mod in ts.named_modules():
            if mod.original_name in ("MLP", "Sequential"):
                first = next(c for c in mod.children() if c.original_name == "Linear")
                key = (first.weight.data_ptr(), tuple(first.weight.shape))
                if key not in self.cache:
                    self.cache[key] = Seq(mod)
                    self.mlps[f"m{len(self.mlps)}"] = self.cache[key]
                self.by_path[name] = [k for k, v in self.mlps.items() if v is self.cache[key]][0]
        self.use_cond = True          # False: every MLP runs every step (all-Where graph)
        self.heads = nn.ModuleDict()
        self.head_of: Dict[str, str] = {}
        for name, mod in ts.named_modules():
            kind = mod.original_name
            if kind in ("LazyEuler", "LazyHW"):
                core = getattr(mod.net.m, "mlp")
                if core.original_name == "SymMLP":
                    h = Head(self.seq(name + ".net.m.mlp.mlp"), (core.op, core.osign, core.ap, core.asign), core.alpha,
                             mod.net.lo, mod.net.hi)
                else:
                    h = Head(self.seq(name + ".net.m.mlp"), None, 0.0, mod.net.lo, mod.net.hi)
            elif kind in ("LazyHA", "LazyHAW"):
                ha = mod.net.m if kind == "LazyHAW" else mod.net
                core = ha.core
                pre = name + (".net.m" if kind == "LazyHAW" else ".net")
                h = Head(self.seq(pre + ".core.core"), (core.observation_permutation, core.observation_sign,
                         core.action_permutation, core.action_sign), core.weight,
                         mod.net.lo if kind == "LazyHAW" else None, mod.net.hi if kind == "LazyHAW" else None)
            else:
                continue
            self.head_of[name] = f"h{len(self.heads)}"
            self.heads[self.head_of[name]] = h

    # ---------------------------------------------------------------- helpers
    def mod(self, path: str):
        m = self.ts
        for p in path.split("."):
            if p:
                m = getattr(m, p)
        return m

    def seq(self, path: str) -> Seq:
        return self.mlps[self.by_path[path]]

    # ---------------------------------------------------------------- nets
    def filt_fwd(self, P, x, S, blend: float, clip: float):
        """EulerHeading / HeadingWrapper forward filter update (float32 tensors). P = path of the wrapper."""
        m = self.mod(P)
        i, e, fh, st = S[P + ".i"], S[P + ".e"], S[P + ".fh"], S[P + ".started"]
        blk = x[0, 18:18 + 3 * m.hist].reshape(m.hist, 3)
        bf = torch.max(torch.abs(blk - blk[-1:])) == 0.0
        rst = bf | (st[0] == 0.0)
        i, e, fh, st = W(rst, torch.zeros_like(i), i), W(rst, torch.zeros_like(e), e), W(rst, torch.zeros_like(fh), fh), \
            W(rst, torch.zeros_like(st), st)
        if blend > 0.0:
            w = x[0, 33:36] / m.ang_scale
            wz = w[2]
            g = x[0, 51:54]
            rate = torch.neg(w[1] * g[1] + w[2] * g[2]) / torch.clamp(g[1] * g[1] + g[2] * g[2], 0.25)
            wz = wz + (rate - wz) * blend
        else:
            wz = x[0, m.ang_z] / m.ang_scale
        cmd = x[0, m.cmd_z]
        v = torch.linalg.vector_norm(x[0, m.cmd_x:m.cmd_x + 2]).reshape(1)
        if m.gate_v0 <= 0.0:
            gate = torch.ones_like(v)
        else:
            gate = torch.clamp((v - m.gate_v0) / max(m.gate_v1 - m.gate_v0, 1e-6), 0.0, 1.0)
        err = gate * (wz - cmd).reshape(1)
        i0 = torch.clamp(i * (1.0 - m.dt / m.tau_i) + err * m.dt, -clip, clip)
        e1 = e + (err - e) * (m.dt / m.tau_e)
        f = torch.stack([i0[0] * m.si, e1[0] * m.se]).reshape(1, 2)
        fh2 = W(st[0] == 0.0, f.repeat(1, m.hist), torch.cat([fh[:, 2:], f], 1))
        return {"i": i0, "e": e1, "fh": fh2, "started": torch.ones_like(st)}, fh2

    def filt_tick(self, P, x, S, blend: float, clip: float):
        """LazyEuler / LazyHW tick (Python-float maths in the original)."""
        m = self.mod(P)
        xd = D(x[0])
        fh = S[P + ".fh"]
        s0, s1, s2 = D(S[P + ".i"][0]), D(S[P + ".e"][0]), D(S[P + ".started"][0])
        rst = frames_const(x, 18, 3) | (s2 == 0.0)
        z = c64(0.0)
        s0, s1, s2 = W(rst, z, s0), W(rst, z, s1), W(rst, z, s2)
        fh = W(rst, torch.zeros_like(fh), fh)
        w1, w2 = xd[34] / m.ang_scale, xd[35] / m.ang_scale
        if blend > 0.0:
            wz = w2
            g1, g2 = xd[52], xd[53]
            rate = -(w1 * g1 + w2 * g2) / bmax(g1 * g1 + g2 * g2, 0.25)
            wz = wz + (rate - wz) * blend
        else:
            wz = xd[m.ang_z] / m.ang_scale
        cmd = xd[m.cmd_z]
        v = torch.sqrt(xd[m.cmd_x] * xd[m.cmd_x] + xd[m.cmd_x + 1] * xd[m.cmd_x + 1])
        if m.gate_v0 <= 0.0:
            gate = c64(1.0)
        else:
            gate = bclamp((v - m.gate_v0) / max(m.gate_v1 - m.gate_v0, 1e-6), 0.0, 1.0)
        err = gate * (wz - cmd)
        i0 = bclamp(s0 * (1.0 - m.dt / m.tau_i) + err * m.dt, -clip, clip)
        if blend > 0.0:
            e1 = s1 + (err - s1) * (m.dt / m.tau_e)
        else:
            e1 = s1 + (m.dt / m.tau_e) * (err - s1)
        f = F(torch.stack([i0 * m.si, e1 * m.se])).reshape(1, 2)
        fh2 = W(s2 == 0.0, f.repeat(1, m.hist), torch.cat([fh[:, 2:], f], 1))
        return {"i": F(i0).reshape(1), "e": F(e1).reshape(1), "fh": fh2, "started": torch.ones(1)}

    def ha_fwd(self, P, x, S):
        """Stride HeadingActor forward filter update (float32)."""
        m = self.mod(P)
        bf = all7_const(x)
        if m.legacy_reset:
            bf = frames_const(x, 18, 3)
        ig, fl, fh, st = S[P + ".integral"], S[P + ".filtered"], S[P + ".feature_history"], S[P + ".started"]
        rst = bf | (st[0] == 0.0)
        ig, fl, fh, st = W(rst, torch.zeros_like(ig), ig), W(rst, torch.zeros_like(fl), fl), \
            W(rst, torch.zeros_like(fh), fh), W(rst, torch.zeros_like(st), st)
        speed = torch.linalg.vector_norm(x[:, 15:17], 2, [1])
        gate = torch.clamp((speed - m.gate_start) / (0.8 - m.gate_start), 0.0, 1.0)
        measured = x[:, 35] / 0.25
        if m.yaw_rate_blend > 0.0:
            gyro, grav = x[:, 33:36] / 0.25, x[:, 51:54]
            den = torch.clamp(torch.sum(torch.square(grav[:, 1:]), [1]), 0.25)
            yaw_rate = torch.neg(torch.sum(gyro[:, 1:] * grav[:, 1:], [1])) / den
            straight = torch.neg(torch.clamp(torch.abs(x[:, 17]) / 0.3, 0.0, 1.0)) + 1.0
            measured = measured + straight * m.yaw_rate_blend * (yaw_rate - measured)
        error = gate * (measured - x[:, 17])
        decay = 1.0 - 0.02 / m.tau_i if m.tau_i > 0.0 else 1.0
        ig2 = torch.clamp(ig * decay + error * 0.02, -1.5, 1.5)
        fl2 = fl + (error - fl) * (0.02 / m.tau_e)
        if m.reset_when_stopped:
            moving = speed > m.gate_start
            ig2, fl2 = W(moving, ig2, torch.zeros_like(ig2)), W(moving, fl2, torch.zeros_like(fl2))
        feature = torch.stack([ig2, fl2], -1) * 2.0
        fh2 = W(st[0] != 0.0, torch.cat([fh[:, 2:], feature], 1), feature.repeat(1, 6))
        return {"integral": ig2, "filtered": fl2, "feature_history": fh2, "started": torch.ones_like(st)}, fh2

    def ha_tick(self, P, x, S):
        """LazyHA / LazyHAW tick (Python floats)."""
        m = self.mod(P)
        xd = D(x[0])
        bf = all7_const(x)
        if m.legacy_reset:
            bf = frames_const(x, 18, 3)
        fh = S[P + ".feature_history"]
        started = S[P + ".started"][0] != 0.0
        rst = bf | ~started
        started = started & ~rst
        z = c64(0.0)
        s0, s1 = W(rst, z, D(S[P + ".integral"][0])), W(rst, z, D(S[P + ".filtered"][0]))
        fh = W(rst, torch.zeros_like(fh), fh)
        speed = torch.sqrt(xd[15] * xd[15] + xd[16] * xd[16])
        gate = bclamp((speed - m.gate_start) / (0.8 - m.gate_start), 0.0, 1.0)
        measured = xd[35] / 0.25
        if m.yaw_rate_blend > 0.0:
            g1, g2 = xd[52], xd[53]
            den = bmax(g1 * g1 + g2 * g2, 0.25)
            yaw_rate = -((xd[34] / 0.25) * g1 + (xd[35] / 0.25) * g2) / den
            straight = -bclamp(torch.abs(xd[17]) / 0.3, 0.0, 1.0) + 1.0
            measured = measured + straight * m.yaw_rate_blend * (yaw_rate - measured)
        error = gate * (measured - xd[17])
        decay = 1.0 - 0.02 / m.tau_i if m.tau_i > 0.0 else 1.0
        ig = bclamp(decay * s0 + 0.02 * error, -1.5, 1.5)
        fl = s1 + (0.02 / m.tau_e) * (error - s1)
        if m.reset_when_stopped:
            moving = speed > m.gate_start
            ig, fl = W(moving, ig, z), W(moving, fl, z)
        feature = F(torch.stack([ig * 2.0, fl * 2.0])).reshape(1, 2)
        fh2 = W(started, torch.cat([fh[:, 2:], feature], 1), feature.repeat(1, 6))
        return {"integral": F(ig).reshape(1), "filtered": F(fl).reshape(1), "feature_history": fh2,
                "started": torch.ones(1)}

    def lazy_net(self, P, x, S, run):
        """One Lazy*-wrapped net at path P. Returns its action (valid where run) and writes its filter state:
        forward path where run, tick path elsewhere (exactly what the TorchScript tree does)."""
        lz = self.mod(P)
        kind = lz.original_name
        if kind in ("LazyEuler", "LazyHW"):
            fp = P + ".net.m"
            blend = float(self.mod(fp).blend) if kind == "LazyEuler" else 0.0
            clip = float(self.mod(fp).clip_i) if kind == "LazyEuler" else 1.5
            fs, fh = self.filt_fwd(fp, x, S, blend, clip)
            ts = self.filt_tick(fp, x, S, blend, clip)
            inp = torch.cat([x, fh.expand(x.shape[0], -1)], 1)
        elif kind in ("LazyHA", "LazyHAW"):
            fp = P + (".net.m" if kind == "LazyHAW" else ".net")
            fs, fh = self.ha_fwd(fp, x, S)
            ts = self.ha_tick(fp, x, S)
            inp = torch.cat([x, fh], 1)
        else:
            raise ValueError(kind)
        head = self.heads[self.head_of[P]]
        if self.use_cond:
            a = torch.cond(run, head, lambda i: torch.zeros_like(i[:, :16]), (inp,))
        else:
            a = head(inp)
        for k in fs:
            S[f"{fp}.{k}"] = W(run, fs[k], ts[k])
        return a

    def grip(self, P, x):
        m = self.mod(P)
        f = torch.clamp((x[:, 18:246] - m.mean) / m.scale, -10.0, 10.0)
        return torch.sigmoid(self.seq(P + ".network")(f))

    def tilt_est(self, P, o, S):
        m = self.mod(P)
        x = (o - m.mu) / m.sd
        hx = S[P + ".hx"]
        c = m.cell
        gi = Fn.linear(x, c.weight_ih, c.bias_ih).chunk(3, 1)
        gh = Fn.linear(hx, c.weight_hh, c.bias_hh).chunk(3, 1)
        r = torch.sigmoid(gh[0] + gi[0])
        z = torch.sigmoid(gh[1] + gi[1])
        n = torch.tanh(gi[2] + gh[2] * r)
        h = (hx - n) * z + n
        S[P + ".hx"] = h
        g = o[:, 6:9] + self.seq(P + ".head")(torch.cat([h, x], 1))
        return g / torch.clamp_min(torch.linalg.vector_norm(g, 2, [1], True), 1e-6)

    # ---------------------------------------------------------------- blocks (outermost first)
    def clamp_root(self, x, S):
        m = self.ts
        hist = S["hist"]
        o = torch.cat([x[:, :246], hist.reshape(1, -1), x[:, 246 + 16 * H:]], 1)
        a = self.rise_ramp("inner", o, S)
        a = W(torch.isfinite(a), a, torch.zeros_like(a))
        S["hist"] = torch.cat([hist[1:], torch.clamp(a[0:1], -100.0, 100.0)], 0)
        q = m.default + x[:, 134:150]
        dq = x[:, 230:246] / m.jv_scale
        if m.predict > 0.0:
            dq = W(m.legs, dq, dq + m.predict * (dq - x[:, 214:230] / m.jv_scale))
        v = torch.maximum(torch.minimum(dq, m.vcorner), -m.vcorner)
        hi_s = torch.minimum(m.sat * (1.0 - v / m.vnl), m.effort)
        lo_s = torch.maximum(m.sat * (-1.0 - v / m.vnl), -m.effort)
        hi_s = W(m.legs, hi_s, m.wheel_cap * hi_s)
        lo_s = W(m.legs, lo_s, m.wheel_cap * lo_s)
        w = torch.abs(dq) * m.kn
        drive = torch.clamp(torch.minimum(torch.full_like(w, 38.71), 53.34 - 0.9759 * w - 0.04997 * w * w), min=0.0)
        drive = W(w > 24.3, torch.zeros_like(w), drive) * m.kn
        hi = torch.clamp(drive - m.bmargin, min=0.0)
        lo, hi = W(m.legs, -hi, lo_s), W(m.legs, hi, hi_s)
        t = W(m.is_pos, m.default + a * m.scale, a * m.scale)
        t = torch.maximum(torch.minimum(t, m.thi), m.tlo)
        kp, kd = torch.clamp(m.kp, min=1e-6), torch.clamp(m.kd, min=1e-6)
        tmin = W(m.is_pos, q + (lo + m.kd * dq) / kp, dq + lo / kd)
        tmax = W(m.is_pos, q + (hi + m.kd * dq) / kp, dq + hi / kd)
        t = torch.maximum(torch.minimum(t, tmax), tmin)
        b = W(m.is_pos, (t - m.default) / m.scale, t / m.scale)
        return a + 1.0 * (b - a)

    def rise_ramp(self, P, x, S):
        m = self.mod(P)
        raw = x[0, 0:18:3]
        c = D(raw[-1])
        finite = torch.all(torch.isfinite(raw)) & (c >= m.vlo) & (c <= m.vhi)
        hist, held, started = S[P + ".hist"], S[P + ".held"], S[P + ".started"]
        init = backfilled(x) | (started[0] == 0.0)
        hist0 = W(init, torch.clamp(raw, max=0.0), hist)
        held0 = W(init, torch.zeros_like(held), held)
        prev, hd = D(hist0[-1]), D(held0[0])
        s = W(c <= prev, c,
              W(prev < m.hold_v, lmin(c, prev + m.up_lo, m.hold_v),
                W(hd < m.hold_n, prev, bmin(c, prev + m.up_hi))))
        held1 = W((s >= m.hold_v - 1e-6) & (c > m.hold_v), held0 + 1.0,
                  W(s < m.hold_v - 1e-6, torch.zeros_like(held0), held0))
        hist1 = torch.cat([hist0[1:], F(s).reshape(1)])
        o = W(torch.all(hist1 == raw), x, put(x, CMD_COLS, hist1))
        S[P + ".hist"] = W(finite, hist1, hist)
        S[P + ".held"] = W(finite, held1, held)
        S[P + ".started"] = W(finite, torch.ones_like(started), torch.zeros_like(started))
        return self.tilt_fix(P + ".inner", W(finite, o, x), S)

    def tilt_fix(self, P, x, S):
        m = self.mod(P)
        o = torch.cat([x[:, 15:18], x[:, 33:36], x[:, 51:54], x[:, 134:150], x[:, 230:246], x[:, 326:342],
                       x[:, 357:360]], 1)
        g = self.tilt_est(P + ".est", o, S)
        ring, fresh = S[P + ".ring"], S[P + ".fresh"]
        ring = W(fresh[0] > 0.5, x[:, 36:54], ring)
        ring = torch.cat([ring[:, 3:], g], 1)
        S[P + ".ring"] = ring
        S[P + ".fresh"] = torch.zeros_like(fresh)
        w = bclamp((D(x[0, 15]) - m.gate_lo) / (m.gate_hi - m.gate_lo), 0.0, 1.0)
        grav = F(w) * ring + F(1.0 - w) * x[:, 36:54]
        oi = torch.cat([x[:, :36], grav, x[:, 54:]], 1)
        return self.gyro_cal(P + ".inner", oi, S)

    def gyro_cal(self, P, x, S):
        m = self.mod(P)
        xd = D(x[0])
        cmd = lmax(torch.abs(xd[15]), torch.abs(xd[16]), torch.abs(xd[17]))
        pose = lmax(torch.abs(xd[357]), torch.abs(xd[358]), torch.abs(xd[359]))
        jsum = c64(0.0)
        for i in m.legs_l:
            jsum = jsum + torch.abs(xd[i])
        jv = jsum / float(len(m.legs_l)) / 0.05
        g0, g1, g2 = xd[33] / 0.25, xd[34] / 0.25, xd[35] / 0.25
        still = (cmd < m.cmd_eps) & (pose < 1e-3) & (jv < m.still_jv) & \
            (torch.sqrt(g0 * g0 + g1 * g1 + g2 * g2) < m.still_w)
        bias, n, te = S[P + ".bias"], S[P + ".n"], S[P + ".tilt_e"]
        b0, b1, b2, nd = D(bias[0, 0]), D(bias[0, 1]), D(bias[0, 2]), D(n[0])
        a = bmax(1.0 / (nd + 1.0), m.alpha)
        sb0, sb1, sb2 = b0 + a * (g0 - b0), b1 + a * (g1 - b1), b2 + a * (g2 - b2)
        odo = torch.zeros((), dtype=torch.bool)
        ob2 = b2
        if m.odo_k > 0.0:
            vx = xd[15]
            wl = [xd[i] / 0.05 for i in m.wheels_l]
            rolling = (vx > 0.3) & (vx <= m.odo_vmax) & (pose < 1e-3) & (jv < m.odo_jv) & \
                (lmin(wl[0], wl[1], wl[2], wl[3]) > m.odo_wmin)
            yf = 2.0 * m.odo_k * (wl[1] - wl[0])
            yr = 2.0 * m.odo_k * (wl[3] - wl[2])
            odo = ~still & rolling & (torch.abs(yf - yr) < m.odo_agree)
            ob2 = b2 + m.odo_a * (g2 - 0.5 * (yf + yr) - b2)
        nb0, nb1 = W(still, sb0, b0), W(still, sb1, b1)
        nb2 = W(still, sb2, W(odo, ob2, b2))
        S[P + ".bias"] = W(still | odo, F(torch.stack([nb0, nb1, nb2])).reshape(1, 3), bias)
        S[P + ".n"] = W(still, n + 1.0, n)
        oi = torch.cat([x[:, :18], x[:, 18:36] - F(torch.stack([0.25 * nb0, 0.25 * nb1, 0.25 * nb2])).repeat(6),
                        x[:, 36:]], 1)
        if m.tilt_kp > 0.0:
            c = min(0.02 * m.tilt_kp, 1.0)
            t0 = D(te[0, 0]) + c * (nb0 / m.tilt_kp - D(te[0, 0]))
            t1 = D(te[0, 1]) + c * (nb1 / m.tilt_kp - D(te[0, 1]))
            t2 = D(te[0, 2]) + c * (nb2 / m.tilt_kp - D(te[0, 2]))
            te2 = F(torch.stack([t0, t1, t2])).reshape(1, 3)
            S[P + ".tilt_e"] = te2
            gr = x[:, 36:54].reshape(6, 3)
            k = 1.0 - bclamp((xd[15] - m.tilt_off_lo) / max(m.tilt_off_hi - m.tilt_off_lo, 1e-6), 0.0, 1.0)
            gc = gr - F(k) * torch.linalg.cross(gr, te2.expand(6, 3), dim=1)
            gc = gc / torch.linalg.vector_norm(gc, dim=1, keepdim=True).clamp(min=1e-6) * \
                torch.linalg.vector_norm(gr, dim=1, keepdim=True)
            oi = torch.cat([oi[:, :36], gc.reshape(1, 18), oi[:, 54:]], 1)
        return self.unstick(P + ".inner", oi, S)

    def unstick(self, P, x, S):
        m = self.mod(P)
        c = D(x[0, 15])
        pose_on = torch.max(torch.abs(x[0, 357:360])) > 1e-3
        v = D(x[0, m.widx].abs().mean() * (0.086 / 0.05))
        slow, phase, t, free, w, events = (S[P + "." + k] for k in ("slow", "phase", "t", "free", "w", "events"))
        ph = D(phase[0])
        A = (c <= 0.3) | pose_on
        B = ~A & (ph == 0.0)
        C = ~A & (ph == 1.0)
        E = ~A & (ph != 0.0) & (ph != 1.0)
        one, zero = torch.ones_like(phase), torch.zeros_like(phase)
        # B: waiting for a stall
        gyro = D(torch.linalg.vector_norm(x[0, 33:36] / 0.25))
        calm = torch.ones((), dtype=torch.bool) if m.calm_w <= 0.0 else (gyro < m.calm_w)
        slow_b = W(calm & (v < bmax(m.stuck_v, m.stuck_frac * bmin(c, 2.0))), slow + 1.0, zero)
        trig = D(slow_b[0]) >= m.stuck_n
        # C: backing up
        t_c = t + 1.0
        back_done = D(t_c[0]) >= m.back_n
        # E: charging
        t_e = t + 1.0
        free_e = W(v > m.free_v, free + 1.0, zero)
        charge_done = (D(free_e[0]) >= m.free_n) | (D(t_e[0]) >= m.charge_n)
        new_phase = W(A, zero, W(B, W(trig, one, phase), W(C, W(back_done, 2.0 * one, phase), W(charge_done, zero, phase))))
        new_slow = W(A, zero, W(B, W(trig, zero, slow_b), slow))
        new_t = W(B, W(trig, zero, t), W(C, W(back_done, zero, t_c), W(E, t_e, t)))
        new_free = W(C, W(back_done, zero, free), W(E, free_e, free))
        new_events = W(B & trig, events + 1.0, events)
        ph2 = W(A, c64(0.0), W(B, W(trig, c64(1.0), ph), W(C, W(back_done, c64(2.0), ph), W(charge_done, c64(0.0), ph))))
        S[P + ".phase"], S[P + ".slow"], S[P + ".t"], S[P + ".free"], S[P + ".events"] = \
            new_phase, new_slow, new_t, new_free, new_events
        oi = W(ph2 == 1.0, put(x, CMD_COLS, torch.tensor([m.back_v], dtype=f32)), x)
        oe = put(x, CMD_COLS, torch.tensor([m.charge_v], dtype=f32))
        a_in = self.head_hold(P + ".inner", oi, S)
        tgt = W(ph2 == 2.0, c64(1.0), c64(0.0))
        wd = D(w[0])
        w2 = W(tgt > wd, bmin(wd + m.fade * 2.0, tgt), bmax(wd - m.fade, tgt))
        S[P + ".w"] = F(w2).reshape(1)
        run = w2 > 0.0
        a_es = self.lazy_net(P + ".esc", oe, S, run)
        return W(run, F(1.0 - w2) * a_in + F(w2) * a_es, a_in)

    def head_hold(self, P, x, S):
        m = self.mod(P)
        vx = D(x[0, 15])
        side = lmax(torch.abs(D(x[0, 16])), torch.abs(D(x[0, 17])), D(torch.max(torch.abs(x[0, 357:360]))))
        early = backfilled(x) | (vx < m.v_on) | (side > m.cmd_eps) | ~torch.all(torch.isfinite(x[0, 15:18]))
        gw, gcnt, u_last, psi, y = (S[P + "." + k] for k in ("gw", "gcnt", "u_last", "psi", "y"))
        w = x[0, 33:36] / 0.25
        g = x[0, 51:54]
        gw1, gcnt1 = gw, gcnt
        if m.dist_on:
            dist = (torch.abs(D(g[1])) > m.d_g) | (torch.abs(D(w[0])) > m.d_wx) | \
                (torch.abs(D(w[2]) - D(u_last[0])) > m.d_wz)
            pos = D(gcnt[0]) > 0.0
            gw1 = W(dist, torch.zeros_like(gw), W(pos, gw, torch.clamp(gw + m.d_up, max=1.0)))
            gcnt1 = W(dist, torch.full_like(gcnt, float(m.d_hold)), W(pos, gcnt - 1.0, gcnt))
            if m.dist_reset:
                raise NotImplementedError("dist_reset")
        rate = torch.neg(w[1] * g[1] + w[2] * g[2]) / torch.clamp(g[1] * g[1] + g[2] * g[2], min=0.25)
        if m.euler_hi >= 0.0:
            e = W(vx > m.hi_v, c64(m.euler_hi), c64(m.euler))
        else:
            e = c64(m.euler)
        rate = w[2] + F(e) * (rate - w[2])
        psi1 = psi + 0.02 * rate
        sl = self.slip(m, vx)
        y1 = y + F(0.02 * vx) * torch.sin(psi1 + F(sl))
        sc = W(vx > m.hi_v, c64(m.hi_scale), c64(1.0))
        zero_sc = sc <= 0.0
        u = (F(sc) * (-m.k_psi * (psi1 + F(sl)) - m.k_y * y1)).clamp(-m.u_max, m.u_max)
        if m.dist_on:
            u = u * gw1
        o = put(x, TURN_COLS, x[0, 2:18:3] + u)
        z = torch.zeros_like(psi)
        S[P + ".psi"] = W(early | zero_sc, z, psi1)
        S[P + ".y"] = W(early | zero_sc, z, y1)
        S[P + ".gw"] = W(early, torch.ones_like(gw), gw1)
        S[P + ".gcnt"] = W(early, torch.zeros_like(gcnt), gcnt1)
        S[P + ".u_last"] = W(early, z, W(zero_sc, u_last, u.reshape(1))) if m.dist_on else W(early, z, u_last)
        return self.speed_bands(P + ".inner", W(early | zero_sc, x, o), S)

    @staticmethod
    def slip(m, v):
        sv, sr = list(m.slip_v), list(m.slip_r)
        n = len(sv)
        res = c64(sr[n - 1])
        for i in range(n - 1, 0, -1):
            a = (v - sv[i - 1]) / max(sv[i] - sv[i - 1], 1e-6)
            res = W(v <= sv[i], sr[i - 1] + a * (sr[i] - sr[i - 1]), res)
        return W(v <= sv[0], c64(sr[0]), res)

    def speed_bands(self, P, x, S):
        m = self.mod(P)
        xd = D(x[0])
        names = ("started", "turn", "ti", "s", "spf", "shold", "rmem", "slope", "scnt", "tcnt", "sel", "w")
        st = {k: D(S[P + "." + k][0]) for k in names}
        c = xd[m.cmd]
        first = frames_const(x, 54, 16) | (st["started"] == 0.0)
        wzc = xd[m.cmd + 2]
        tmod = torch.zeros((), dtype=torch.bool)
        mid_turn = x
        ti_out = c64(0.0)
        if m.turn_ki > 0.0:
            tmod = (st["turn"] > 0.0) & ~first
            lim = m.turn_max / m.turn_ki
            ti = bclamp(st["ti"] + 0.02 * (wzc - xd[35] / 0.25), -lim, lim)
            ti_out = W(tmod, ti, c64(0.0))
            mid_turn = put(x, TURN_COLS, (x[0, 2:18:3] + F(m.turn_ki * ti)).clamp(-m.turn_max, m.turn_max))
        S[P + ".ti"] = F(ti_out).reshape(1)
        s = W(first, c, bmax(c, st["s"] - m.dv))
        S[P + ".s"] = F(s).reshape(1)
        S[P + ".started"] = torch.ones(1)
        pose_on = lmax(torch.abs(xd[m.pose0]), torch.abs(xd[m.pose0 + 1]), torch.abs(xd[m.pose0 + 2])) > 1e-3
        wz = torch.abs(wzc)
        turn0 = W(first, c64(0.0), st["turn"])
        tcnt0 = W(first, c64(0.0), st["tcnt"])
        phi = c64(0.0)
        shold, rmem = st["shold"], st["rmem"]
        if m.need_phi:
            sx, sz = c64(0.0), c64(0.0)
            zn = []
            for l in range(4):
                t1 = m.q0l[4 * l + 1] + xd[134 + 4 * l + 1]
                t12 = t1 + m.q0l[4 * l + 2] + xd[134 + 4 * l + 2]
                sg = 1.0 if l < 2 else -1.0
                zl = -0.25 * torch.cos(t1) - 0.22088 * torch.cos(t12)
                zn.append(zl)
                sx = sx + sg * (m.hxl[l] - 0.25 * torch.sin(t1) - 0.22088 * torch.sin(t12))
                sz = sz + sg * zl
            rel = atan2_d(sz * 0.5, sx * 0.5)
            body = asin_d(bmax(-1.0, bmin(1.0, -xd[51])))
            raw = body + rel
            phi = W(first, raw, st["spf"] + m.sl_a * (raw - st["spf"]))
            S[P + ".spf"] = F(phi).reshape(1)
            if m.riser_on:
                zo = []
                for l in range(4):
                    t1 = m.q0l[4 * l + 1] + xd[54 + 4 * l + 1]
                    zo.append(-0.25 * torch.cos(t1) - 0.22088 * torch.cos(t1 + m.q0l[4 * l + 2] + xd[54 + 4 * l + 2]))
                mn = (zn[0] + zn[1] + zn[2] + zn[3]) * 0.25
                mo = (zo[0] + zo[1] + zo[2] + zo[3]) * 0.25
                dz = c64(0.0)
                for l in range(4):
                    dz = bmax(dz, torch.abs((zn[l] - mn) - (zo[l] - mo)))
                ev = dz > m.riser
                shold = W(first, c64(0.0), W(ev, c64(float(m.riser_n)), bmax(0.0, shold - 1.0)))
                rmem = W(first, c64(0.0), W(ev, c64(float(m.riser_mem)), bmax(0.0, rmem - 1.0)))
                S[P + ".shold"] = F(shold).reshape(1)
                S[P + ".rmem"] = F(rmem).reshape(1)
        smooth = torch.ones((), dtype=torch.bool) if not m.riser_on else (shold == 0.0)
        slope = st["slope"]
        if m.sl_on <= 1.0:
            pf = torch.sin(phi)
            scnt = st["scnt"]
            off = first | pose_on | (c < m.sl_vmin)
            if m.sl_wmin <= 0.0:
                rolling = torch.ones((), dtype=torch.bool)
            else:
                rolling = (rmem == 0.0) if m.riser_mem > 0 else torch.zeros((), dtype=torch.bool)
                wsum = c64(0.0)
                for k in range(24):
                    wsum = wsum + xd[153 + 4 * k]
                rolling = rolling | (wsum / 24.0 >= m.sl_wmin)
            sa = W((pf > m.sl_on) & smooth & rolling, scnt + 1.0, c64(0.0))
            on_a = sa >= float(m.sl_non)
            slope_a, sa = W(on_a, c64(1.0), slope), W(on_a, c64(0.0), sa)
            sb = W(pf < m.sl_off, scnt + 1.0, c64(0.0))
            off_b = sb >= float(m.sl_noff)
            slope_b, sb = W(off_b, c64(0.0), slope), W(off_b, c64(0.0), sb)
            slope = W(off, c64(0.0), W(slope == 0.0, slope_a, slope_b))
            scnt = W(off, c64(0.0), W(st["slope"] == 0.0, sa, sb))
            S[P + ".slope"] = F(slope).reshape(1)
            S[P + ".scnt"] = F(scnt).reshape(1)
        capm = torch.zeros((), dtype=torch.bool)
        if m.sl_cmax < 90.0:
            capm = (slope > 0.0) & (s > m.sl_cmax) & ~pose_on
        s = W(capm, c64(m.sl_cmax), s)
        # turn in place
        tc = (wz >= m.turn_wz) & (torch.abs(c) < m.turn_vx)
        tcnt_a = tcnt0 + 1.0
        turn_a = W(tcnt_a > float(m.turn_hold), c64(1.0), turn0)
        rel_c = (wz < 0.5 * m.turn_wz) | (torch.abs(c) >= m.turn_vx + 0.5)
        tcnt = W(tc, tcnt_a, c64(0.0))
        turn = W(tc, turn_a, W(rel_c, c64(0.0), turn0))
        S[P + ".tcnt"] = F(tcnt).reshape(1)
        S[P + ".turn"] = F(turn).reshape(1)
        one, zer = c64(1.0), c64(0.0)
        sel = W(pose_on | (s >= m.hi_up), zer,
              W((turn > 0.0) & (s < m.lo_up), one,
                W((slope > 0.0) & (s < m.lo_up), one,
                  W(c < 0.0, zer,
                    W(s < m.lo_dn, zer,
                      W((s >= m.lo_up) & (s < m.hi_dn), one,
                        W(first, W((s >= m.lo_up) & (s < m.hi_up), one, zer), st["sel"])))))))
        sel32 = F(sel).reshape(1)
        S[P + ".sel"] = sel32
        w_old = S[P + ".w"]
        w_new = W(first, sel32, (w_old + (sel32 - w_old).clamp(-m.fade, m.fade)).clamp(0.0, 1.0))
        S[P + ".w"] = w_new
        # body levelled with the ramp
        obs = x
        mid = W(tmod, mid_turn, x)
        lv_ok = torch.ones((), dtype=torch.bool) if not m.lv_slope else (slope > 0.0)
        if m.lv_lo < 1.5:
            lev = (phi > m.lv_lo) & (s < m.lv_vmax + 0.5) & lv_ok
            k = bmin(1.0, (phi - m.lv_lo) / max(m.lv_hi - m.lv_lo, 1e-6))
            kv = bmin(1.0, bmax(0.0, (m.lv_vmax + 0.5 - s) / 0.5))
            f = phi * k * k * (3.0 - 2.0 * k) * kv
            cf, sf = F(torch.cos(f)), F(torch.sin(f))
            gx, gz = x[0, 36:54:3], x[0, 38:54:3]
            ol = put(put(x, list(range(36, 54, 3)), gx * cf - gz * sf), list(range(38, 54, 3)), gz * cf + gx * sf)
            obs = W(lev, ol, x)
            mid = W(lev, torch.cat([mid[:, :36], ol[:, 36:54], mid[:, 54:]], 1), mid)
        if m.sl_cmax < 90.0:
            mid = W(capm, cap_cols(mid, CMD_COLS, hi=m.sl_cmax), mid)
        if m.sl_cmin > 0.0:
            mid = W((slope > 0.0) & (c < m.sl_cmin), cap_cols(mid, CMD_COLS, lo=m.sl_cmin), mid)
        wv = D(w_new[0])
        a_o = self.brake_ramp(P + ".outer", obs, S, wv < 1.0)
        run = wv > 0.0
        a_m = self.lazy_net(P + ".mid", mid, S, run)
        return W(run, (1.0 - w_new) * a_o + w_new * a_m, a_o)

    def brake_ramp(self, P, x, S, need):
        m = self.mod(P)
        raw = x[0, 0:18:3]
        c = D(raw[-1])
        finite = torch.all(torch.isfinite(raw)) & (c >= m.vlo) & (c <= m.vhi)
        rampon, hist, started = S[P + ".rampon"], S[P + ".hist"], S[P + ".started"]
        early = backfilled(x) | (started[0] == 0.0) | ~finite
        prev, last_raw = D(hist[-1]), D(raw[-2])
        rc = (c < prev) & (torch.abs(prev - last_raw) < 1e-6)
        rampon1 = W(rc, W(prev > m.gate, torch.ones_like(rampon), torch.zeros_like(rampon)), rampon)
        s = W(c >= prev, c, bmax(c, bmin(prev - m.dv, c + m.span)))
        s = W((s <= m.floor) | (rampon1[0] == 0.0), c, s)
        hist1 = torch.cat([hist[1:], F(s).reshape(1)])
        o = W(torch.all(hist1 == raw), x, put(x, CMD_COLS, hist1))
        S[P + ".hist"] = W(early, W(finite, raw, torch.zeros_like(hist)), hist1)
        S[P + ".started"] = W(early, W(finite, torch.ones_like(started), torch.zeros_like(started)), started)
        S[P + ".rampon"] = W(early, rampon, rampon1)
        return self.input_clip(P + ".inner", W(early, x, o), S, need)

    def input_clip(self, P, x, S, need):
        m = self.mod(P)
        xx = torch.nan_to_num(x, nan=0.0, posinf=m.obs_clip, neginf=-m.obs_clip)
        xx = torch.maximum(torch.minimum(xx, m.hi), m.lo)
        pose = xx[:, m.p0:m.p0 + 3 * m.h].reshape(-1, m.h, 3)
        posed = (pose != 0.0).any(dim=-1)
        vx = xx[:, m.c0:m.c0 + 3 * m.h:3]
        vx = W(posed, torch.clamp(vx, m.cvx_lo, m.cvx_hi), vx)
        xx = put(xx, list(range(m.c0, m.c0 + 3 * m.h, 3)), vx)
        return self.slow_or_stride(P + ".m", xx, S, need)

    def slow_or_stride(self, P, x, S, need):
        m = self.mod(P)
        c = x[0, m.cmd].reshape(1)
        pose_on = torch.max(torch.abs(x[0, m.pose0:m.pose0 + 3])) > 1e-3
        c = W(pose_on | (D(c[0]) < m.rev_min), torch.full_like(c, m.force_c), c)
        vw = (m.wg * x[0, m.widx].abs().mean()).reshape(1)
        bf = backfilled(x)
        sel, smem, started, w_last = (S[P + "." + k] for k in ("sel", "smem", "started", "w_last"))
        smem1 = W(bf | (started[0] == 0.0), c, torch.maximum(c, torch.minimum(smem, torch.maximum(vw, smem - m.dec))))
        S[P + ".smem"] = smem1
        S[P + ".started"] = torch.ones_like(started)
        sm = D(smem1[0])
        one, zer = torch.ones_like(sel), torch.zeros_like(sel)
        init = bf | (w_last[0] < 0.0)
        sel1 = W(init, W(sm >= m.sw_hi, one, zer), W(sm >= m.sw_hi, one, W(sm <= m.sw_lo, zer, sel)))
        wl = W(init, sel1, w_last)
        step = (sel1 - wl).clamp(-m.fade, m.fade)
        w = (wl + step).clamp(0.0, 1.0)
        S[P + ".sel"] = sel1
        S[P + ".w_last"] = w
        wf = D(w[0])
        a_s = self.slow_net(P + ".slow", x, S, need & (wf < 1.0))
        a_f = self.stride_retry(P + ".fast", x, S, need & (wf > 0.0))
        return (1.0 - w) * a_s + w * a_f

    def slow_net(self, P, x, S, need):
        m = self.mod(P)
        w = x[0, m.w0:m.w0 + 3] / m.avs
        dist = bmax(torch.abs(D(w[2]) - D(x[0, m.wzc])), m.rk * torch.abs(D(w[0])))
        u, cnt, started, lat = (S[P + "." + k] for k in ("u", "cnt", "started", "lat"))
        init = backfilled(x) | (started[0] == 0.0)
        z = torch.zeros_like(u)
        u, cnt, lat = W(init, z, u), W(init, z, cnt), W(init, z, lat)
        S[P + ".started"] = torch.ones_like(started)
        f = bclamp((dist - m.lo) / (m.hi - m.lo), 0.0, 1.0)
        s = f * f * (3.0 - 2.0 * f)
        lat = W(s >= 0.5, torch.ones_like(lat), lat)
        cnt = W(dist > m.lo, torch.full_like(cnt, float(m.hold_n)), W(D(cnt[0]) > 0.0, cnt - 1.0, cnt))
        lat = W(D(cnt[0]) <= 0.0, z, lat)
        tgt, ud = D(lat[0]), D(u[0])
        ud = W(tgt > ud, bmin(ud + m.up, tgt), bmax(ud - m.dn, tgt))
        ud = W(s > 0.0, bmax(ud, s), ud)
        S[P + ".u"], S[P + ".cnt"], S[P + ".lat"] = F(ud).reshape(1), cnt, lat
        run_c = need & (ud < 1.0)
        run_s = need & (ud > 0.0)
        a_c = self.lazy_net(P + ".calm", x, S, run_c)
        a_s = self.lazy_net(P + ".shove", x, S, run_s)
        zeros = torch.zeros(1, 16)
        a_c = W(run_c, a_c, zeros)
        a_s = W(run_s, a_s, zeros)
        return W(~run_s, a_c, W(~run_c, a_s, F(1.0 - ud) * a_c + F(ud) * a_s))

    def stride_retry(self, P, x, S, need):
        m = self.mod(P)
        c = D(x[0, 15])
        prev_cmd, supp, calm_lock, retries = (S[P + "." + k] for k in ("prev_cmd", "supp", "calm_lock", "retries"))
        supp = W((c > m.vmin) & (D(prev_cmd[0]) <= m.vmin), torch.full_like(supp, m.win), supp)
        S[P + ".prev_cmd"] = F(c).reshape(1)
        SV = P + ".m"
        st = S[SV + ".st"]
        locked, quiet = D(st[8]) > 0.0, D(st[3]) == 0.0
        cl = W(locked & quiet & (c > m.vmin), calm_lock + 1.0, torch.zeros_like(calm_lock))
        rt = (D(cl[0]) >= float(m.retry)) if m.retry > 0 else torch.zeros((), dtype=torch.bool)
        st8 = W(rt, torch.zeros_like(st[8]), st[8])
        supp = W(rt, torch.full_like(supp, m.win), supp)
        cl = W(rt, torch.zeros_like(cl), cl)
        S[P + ".retries"] = W(rt, retries + 1.0, retries)
        sp = D(supp[0]) > 0.0
        st7 = W(sp, torch.zeros_like(st[7]), st[7])
        S[P + ".supp"] = W(sp, supp - 1.0, supp)
        S[P + ".calm_lock"] = cl
        S[SV + ".st"] = torch.cat([st[:7], st7.reshape(1), st8.reshape(1)])
        return self.stride_v3(SV, x, S, need)

    def stride_v3(self, P, x, S, need):
        m = self.mod(P)
        assert not m.conf_used, "sprint-confidence classifiers not supported"
        bf = all7_const(x)
        # reset(): the four Stride nets and the arbitration state
        for k in self.keys:
            if k == P + ".st" or any(k.startswith(f"{P}.{n}.") for n in ("baseline", "robust", "sprint", "recovery")):
                S[k] = W(bf, torch.zeros_like(S[k]), S[k])
        confidence = 1.0
        gc = torch.ones(1)
        for i in range(len(list(m.grip_classifiers.named_children()))):
            gc = torch.minimum(gc, self.grip(f"{P}.grip_classifiers.{i}", x).reshape(-1))
        xd = D(x[0])
        innovation = c64(0.0)
        for fr in range(5):
            o1, o2 = 36 + 3 * fr, 18 + 3 * fr
            gx, gy, gz = xd[o1], xd[o1 + 1], xd[o1 + 2]
            wx, wy, wz = xd[o2] / .25, xd[o2 + 1] / .25, xd[o2 + 2] / .25
            px = gx + .02 * (gy * wz - gz * wy)
            py = gy + .02 * (gz * wx - gx * wz)
            pz = gz + .02 * (gx * wy - gy * wx)
            dx, dy, dz = px - xd[o1 + 3], py - xd[o1 + 4], pz - xd[o1 + 5]
            innovation = bmax(innovation, torch.sqrt(dx * dx + dy * dy + dz * dz))
        tilt = torch.sqrt(xd[51] * xd[51] + xd[52] * xd[52])
        rate = torch.sqrt((xd[33] / .25) * (xd[33] / .25) + (xd[34] / .25) * (xd[34] / .25))
        pose_max = lmax(torch.abs(xd[357]), torch.abs(xd[358]), torch.abs(xd[359]))
        v = xd[15]
        grip_conf = D(gc[0])
        st = [D(S[P + ".st"][i]) for i in range(9)]
        one, zer = c64(1.0), c64(0.0)
        age = st[0] + 1.
        traction = st[5] * .96 + .04 * grip_conf
        sprint_score = st[6] * .96 + .04 * confidence
        conf_ticks = W(sprint_score > m.threshold, st[1] + 1., zer)
        active = (st[2] > .5) & (sprint_score > m.threshold) & (v >= 7.5)
        tl = W(active, c64(m.sprint_guard_tilt), c64(.3))
        rl = W(active, c64(m.sprint_guard_rate), c64(8.))
        il = W(active, c64(m.sprint_guard_innovation), c64(.085))
        unsafe = (innovation > il) | (tilt > tl) | (rate > rl)
        noisy = W(innovation > .10, c64(150.), bmax(st[4] - 1., 0.))
        guard = W(unsafe, c64(150.), bmax(st[3] - 1., 0.))
        rejected = (age > float(m.warmup_ticks)) & (sprint_score < m.recovery_confidence_threshold) & \
            (v > m.recovery_min_speed)
        rec_score = W(rejected, st[7] + 1., zer)
        rec_hold = W(rec_score >= 10., c64(150.), bmax(st[8] - 1., 0.))
        eligible = (age > float(m.warmup_ticks)) & (conf_ticks >= 25.) & (guard == 0.) & (rec_hold == 0.)
        sprint_w = W(eligible, bmin(st[2] + m.sprint_rise, 1.), bmax(st[2] - .2, 0.))
        S[P + ".st"] = F(torch.stack([age, conf_ticks, sprint_w, guard, noisy, traction, sprint_score, rec_score,
                                      rec_hold]))
        guarded = guard > 0.
        recovery_baseline = guarded & (v > 7.)
        base_cap = lmin(7., W(recovery_baseline, c64(m.recovery_forward_cap), c64(7.)),
                        W(noisy > 0., c64(5.5), c64(7.)))
        base_obs = cap_cols(x, CMD_COLS, hi=F(base_cap))
        grip_ceiling = W(traction > .6, c64(8.), c64(m.low_grip_cap))
        ceiling = bmin(grip_ceiling, W(guarded, c64(m.recovery_forward_cap), c64(8.)))
        robust_obs = cap_cols(x, CMD_COLS, hi=F(ceiling))
        tf = bclamp((v - m.terrain_low) / (m.terrain_high - m.terrain_low), 0., 1.)
        tf = tf * tf * (3. - 2. * tf)
        ff = bclamp((v - 7.) / .5, 0., 1.)
        ff = ff * ff * (3. - 2. * ff) * sprint_w
        pose_fraction = bclamp(1. - pose_max / .03, 0., 1.)
        w = tf * pose_fraction
        w = W(recovery_baseline | (noisy > 0.), zer, w)
        sprint_only = W((v >= m.sprint_from) & (pose_fraction >= 1.), one, zer)
        zero_action = x[:, :16] * 0.
        use_fast = need & (w > 0.)
        run_r = use_fast | (sprint_only > 0.)
        robust = W(run_r, self.lazy_net(P + ".robust", robust_obs, S, run_r), zero_action)
        run_sp = (use_fast & (ff > 0.)) | (sprint_only > 0.)
        sprint = W(run_sp, self.lazy_net(P + ".sprint", x, S, run_sp), zero_action)
        fast = F(1. - ff) * robust + F(ff) * sprint
        run_b = need & (w < 1.0)
        base = W(run_b, self.lazy_net(P + ".baseline", base_obs, S, run_b), zero_action)
        result = F(1. - w) * base + F(w) * fast
        rsel = guarded | (rec_hold > 0.)
        rw = W(rsel & (v > m.recovery_min_speed), one, zer) * pose_fraction
        rw = W(noisy > 0., zer, rw)
        recovery_obs = cap_cols(x, CMD_COLS, hi=m.recovery_forward_cap)
        run_rec = need & (rw > 0.)
        ra = self.lazy_net(P + ".recovery", recovery_obs, S, run_rec)
        result = W(run_rec, F(1. - rw) * result + F(rw) * ra, result)
        result = W(sprint_only > 0., F(1. - sprint_only) * result + F(sprint_only) * sprint, result)
        return result

    # ---------------------------------------------------------------- entry points
    def step(self, x: torch.Tensor, S: Dict[str, torch.Tensor]):
        S = dict(S)
        with F64Scalars():
            a = self.clamp_root(x, S)
        return a, S

    def reset_state(self, S: Dict[str, torch.Tensor], reset: torch.Tensor) -> Dict[str, torch.Tensor]:
        """final.pt's reset(): every block's reset values; the GyroCal bias, count and tilt correction are kept."""
        out = {}
        for k in self.keys:
            v = self.reset_value(k, S[k])
            out[k] = W(reset, v, S[k])
        return out

    def reset_value(self, k: str, cur: torch.Tensor) -> torch.Tensor:
        path, b = k.rsplit(".", 1) if "." in k else ("", k)
        on = self.mod(path).original_name
        if on == "GyroCal":
            return cur
        if on == "SlowOrStride" and b == "w_last":
            return torch.full_like(cur, -1.0)
        if on == "BrakeRamp" and b == "rampon":
            return torch.ones_like(cur)
        if on == "TiltFix" and b == "fresh":
            return torch.ones_like(cur)
        if on == "HeadHold" and b == "gw":
            return torch.ones_like(cur)
        keep = {"Clamp": [], "RiseRamp": ["hist"], "BrakeRamp": ["hist"], "SlowOrStride": ["sel", "smem"],
                "SpeedBands": ["spf", "turn", "ti", "tcnt", "s", "sel", "w"], "TiltFix": [], "Unstick": [],
                "HeadHold": [], "SlowNet": [], "StrideRetry": [], "StrideV3": [], "EulerHeading": [],
                "HeadingWrapper": [], "HeadingActor": [], "TiltEstimator": []}
        # buffers reset() does not touch keep their value (e.g. Clamp.hist is zeroed: listed as not kept)
        if b in keep.get(on, []):
            return cur
        return torch.zeros_like(cur)


class Exported(nn.Module):
    """ONNX entry: (obs[1,360], state[N], reset[1] bool) -> (action[1,16], state_next[N])."""

    def __init__(self, fn: TreeFn):
        super().__init__()
        self.fn = fn
        self.layout = [(k, fn.shapes[k]) for k in fn.keys]

    def unpack(self, flat):
        S, o = {}, 0
        for k, shp in self.layout:
            n = 1
            for d in shp:
                n *= d
            S[k] = flat[o:o + n].reshape(shp)
            o += n
        return S

    def pack(self, S):
        return torch.cat([S[k].reshape(-1) for k, _ in self.layout])

    def forward(self, obs, state, reset):
        S = self.fn.reset_state(self.unpack(state), reset[0])
        a, S = self.fn.step(obs, S)
        return a, self.pack(S)
