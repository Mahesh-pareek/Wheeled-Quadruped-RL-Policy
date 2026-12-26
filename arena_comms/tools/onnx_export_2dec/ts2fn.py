"""Generic TorchScript policy -> stateless, branch-free function, with no knowledge of the policy's blocks.

The interpreter runs the compiled graph inside the .pt (forward and reset, all methods inlined) node by node:
  * values computed only from constants and module attributes are evaluated in Python at conversion time; a `prim::If`
    on such a value takes its branch, a raise on it is checked once
  * a TorchScript scalar computed from a tensor (.item(), float(t), tolist, ...) is a 0-dim tensor (float -> float64,
    int -> int64, bool -> bool); `prim::If` on it runs BOTH branches and merges every output and every write with
    torch.where; a raise inside such a branch marks that branch dead (the other one is taken)
  * `prim::Loop` with a fixed trip count is unrolled; a data-dependent continue flag becomes an "active" mask
  * buffers are a functional store (writes through views become select/slice scatters); every buffer the graph writes
    is state, passed in and out; the rest are constants
  * TorchScript scalar semantics: doubles, exact float64 constants, max(a, b) = a > b ? a : b, list max/min keep the
    first element unless a later one is strictly larger / smaller
Run it under torch.export and export to ONNX (export_generic.py). An op the interpreter does not know raises an error
naming it; nothing is guessed.
"""
import math
from typing import Any, Dict, List, Tuple

import torch

f64, i64 = torch.float64, torch.int64


class ConvertError(RuntimeError):
    pass


class Dead(Exception):
    """A branch that raises (shape checks etc.): the other branch is the result."""


class Uninit:
    pass


UNINIT = Uninit()


class Sym:
    """A TorchScript scalar whose value is only known at run time."""
    __slots__ = ("t", "ty")

    def __init__(self, t: torch.Tensor, ty: str):
        self.t, self.ty = t, ty     # ty: float | int | bool

    def __repr__(self):
        return f"Sym({self.ty})"


class Ref:
    """A tensor: a store entry plus a chain of view ops (select / slice / reshape ...)."""
    __slots__ = ("sid", "views")

    def __init__(self, sid, views=()):
        self.sid, self.views = sid, tuple(views)


class LRef:
    """A mutable TorchScript list living in the store."""
    __slots__ = ("sid",)

    def __init__(self, sid):
        self.sid = sid


class Mod:
    __slots__ = ("m", "path")

    def __init__(self, m, path):
        self.m, self.path = m, path


def c64(v):
    return torch.tensor(float(v), dtype=f64)


def tdtype(ty):
    return {"float": f64, "int": i64, "bool": torch.bool}[ty]


def as_t(v, ty=None):
    """scalar (static or Sym) -> 0-dim tensor of TorchScript type ty."""
    if isinstance(v, Sym):
        return v.t if ty is None or v.ty == ty else v.t.to(tdtype(ty))
    if isinstance(v, bool):
        return torch.tensor(v, dtype=torch.bool if ty in (None, "bool") else tdtype(ty))
    if isinstance(v, int):
        return torch.tensor(v, dtype=i64 if ty in (None, "int") else tdtype(ty))
    if isinstance(v, float):
        return torch.tensor(v, dtype=f64 if ty in (None, "float") else tdtype(ty))
    raise ConvertError(f"not a scalar: {type(v)}")


def sty(v):
    if isinstance(v, Sym):
        return v.ty
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int"
    return "float"


def atan2_d(a, b):
    y = torch.atan2(a.float(), b.float()).to(f64)
    for _ in range(2):
        s, c = torch.sin(y), torch.cos(y)
        den = b * c + a * s
        y = torch.where(den != 0.0, y - (b * s - a * c) / den, y)
    return y


def asin_d(z):
    y = torch.asin(z.float()).to(f64)
    for _ in range(2):
        c = torch.cos(y)
        y = torch.where(c > 1e-12, y - (torch.sin(y) - z) / c, y)
    return y


class Interp:
    def __init__(self, ts: torch.jit.ScriptModule):
        self.ts = ts
        self.graphs = {}
        for meth in ("forward", "reset"):
            g = getattr(ts, meth).graph.copy()
            torch._C._jit_pass_inline(g)
            self.graphs[meth] = g
        self.buffers = dict(ts.named_buffers())
        self.params = {id(p): p for p in ts.parameters()}
        self.written = set()          # buffer paths written by forward or reset
        self.state_keys: List[str] = []
        self.const_cache: Dict[str, torch.Tensor] = {}
        self.unknown = set()

    # ------------------------------------------------------------------ store
    def new_sid(self):
        self.nsid += 1
        return self.nsid

    def fresh(self, t: torch.Tensor) -> Ref:
        sid = self.new_sid()
        self.store[sid] = t
        return Ref(sid)

    def mat(self, r):
        """materialize a Ref (tensor value)."""
        t = self.store[r.sid]
        for v in r.views:
            t = self.apply_view(t, v)
        return t

    @staticmethod
    def apply_view(t, v):
        k = v[0]
        if k == "select":
            return torch.select(t, v[1], v[2])
        if k == "slice":
            return torch.ops.aten.slice.Tensor(t, v[1], v[2], v[3], v[4])
        if k == "reshape":
            return t.reshape(v[1])
        if k == "unsqueeze":
            return t.unsqueeze(v[1])
        if k == "squeeze":
            return t.squeeze(v[1]) if v[1] is not None else t.squeeze()
        if k == "expand":
            return t.expand(v[1])
        raise ConvertError(k)

    def scatter(self, base, views, val):
        if not views:
            return val.to(base.dtype).expand(base.shape).clone() if tuple(val.shape) != tuple(base.shape) \
                else val.to(base.dtype)
        v = views[0]
        child = self.apply_view(base, v)
        new_child = self.scatter(child, views[1:], val)
        k = v[0]
        if k == "select":
            return torch.select_scatter(base, new_child, v[1], v[2])
        if k == "slice":
            return torch.slice_scatter(base, new_child, v[1], v[2], v[3], v[4])
        if k == "reshape":
            return new_child.reshape(base.shape)
        if k == "unsqueeze":
            return new_child.squeeze(v[1])
        if k == "squeeze":
            return new_child.reshape(base.shape)
        raise ConvertError(f"write through view {k}")

    def write(self, r: Ref, val: torch.Tensor):
        if isinstance(r.sid, str) and r.sid.startswith("buf:"):
            self.written.add(r.sid[4:])
        self.store[r.sid] = self.scatter(self.store[r.sid], list(r.views), val)

    # ------------------------------------------------------------------ values
    def arg(self, v):
        """interpreter value -> what a torch op takes."""
        if isinstance(v, Ref):
            return self.mat(v)
        if isinstance(v, Sym):
            return v.t
        if isinstance(v, LRef):
            return [self.arg(e) for e in self.store[v.sid]]
        if isinstance(v, (list, tuple)):
            return type(v)(self.arg(e) for e in v)
        if isinstance(v, Mod):
            raise ConvertError("module passed as a value")
        return v

    def has_sym(self, v):
        if isinstance(v, Sym):
            return True
        if isinstance(v, LRef):
            return any(self.has_sym(e) for e in self.store[v.sid])
        if isinstance(v, (list, tuple)):
            return any(self.has_sym(e) for e in v)
        return False

    def lst(self, v):
        if isinstance(v, LRef):
            return list(self.store[v.sid])
        if isinstance(v, (list, tuple)):
            return list(v)
        raise ConvertError(f"not a list: {type(v)}")

    # ------------------------------------------------------------------ merge (dynamic if)
    def merge(self, c: torch.Tensor, a, b):
        if a is UNINIT:
            return b
        if b is UNINIT:
            return a
        if a is b:
            return a
        if isinstance(a, Mod) or isinstance(b, Mod):
            if isinstance(a, Mod) and isinstance(b, Mod) and a.path == b.path:
                return a
            raise ConvertError("modules differ between branches")
        if a is None and b is None:
            return None
        if isinstance(a, (str, torch.dtype, torch.device)) and a == b:
            return a
        sa = isinstance(a, (Sym, bool, int, float))
        sb = isinstance(b, (Sym, bool, int, float))
        if sa and sb:
            if not isinstance(a, Sym) and not isinstance(b, Sym) and type(a) == type(b) and a == b \
                    and not (isinstance(a, float) and math.copysign(1, a) != math.copysign(1, b)):
                return a
            ty = "float" if "float" in (sty(a), sty(b)) else ("int" if "int" in (sty(a), sty(b)) else "bool")
            if ty == "bool":
                cb = c if c.dtype == torch.bool else c != 0
                if a is True and b is False:
                    return Sym(cb, "bool")
                if a is False and b is True:
                    return Sym(~cb, "bool")
                if b is False:
                    return Sym(cb & as_t(a, "bool"), "bool")
                if a is True:
                    return Sym(cb | as_t(b, "bool"), "bool")
                if a is False:
                    return Sym(~cb & as_t(b, "bool"), "bool")
                if b is True:
                    return Sym(~cb | as_t(a, "bool"), "bool")
            ta, tb = as_t(a, ty), as_t(b, ty)
            if ta is tb:
                return a
            return Sym(torch.where(c, ta, tb), ty)
        if isinstance(a, Ref) and isinstance(b, Ref):
            if a.sid == b.sid and a.views == b.views:
                return a
            ta, tb = self.mat(a), self.mat(b)
            if ta is tb:
                return a
            return self.fresh(torch.where(c, ta, tb))
        if isinstance(a, LRef) and isinstance(b, LRef):
            if a.sid == b.sid:
                return a
            ea, eb = self.store[a.sid], self.store[b.sid]
            if len(ea) != len(eb):
                raise ConvertError("lists of different length in branches")
            sid = self.new_sid()
            self.store[sid] = tuple(self.merge(c, x, y) for x, y in zip(ea, eb))
            return LRef(sid)
        if isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b):
            return tuple(self.merge(c, x, y) for x, y in zip(a, b))
        if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            return [self.merge(c, x, y) for x, y in zip(a, b)]
        raise ConvertError(f"cannot merge {type(a)} / {type(b)}")

    def merge_store(self, c, sa, sb):
        out = {}
        for k in set(sa) | set(sb):
            if k not in sa:
                out[k] = sb[k]
            elif k not in sb:
                out[k] = sa[k]
            elif sa[k] is sb[k]:
                out[k] = sa[k]
            elif isinstance(sa[k], tuple):
                out[k] = tuple(self.merge(c, x, y) for x, y in zip(sa[k], sb[k]))
            else:
                out[k] = torch.where(c, sa[k], sb[k])
        return out

    # ------------------------------------------------------------------ graph execution
    def run_block(self, block, env, args):
        for p, a in zip(block.inputs(), args):
            env[p] = a
        for n in block.nodes():
            self.node(n, env)
        ret = block.return_node() if isinstance(block, torch._C.Graph) else block.returnNode()
        return [env[v] for v in ret.inputs()]

    def cond_value(self, v):
        if isinstance(v, bool):
            return v
        if isinstance(v, Sym):
            return v.t if v.ty == "bool" else v.t != 0
        if isinstance(v, (int, float)):
            return bool(v)
        raise ConvertError(f"condition of type {type(v)}")

    def node(self, n, env):
        k = n.kind()
        ins = [env[i] for i in n.inputs()]
        outs = list(n.outputs())
        if k == "prim::Constant":
            env[outs[0]] = self.constant(n)
            return
        if k == "prim::If":
            c = self.cond_value(ins[0])
            blocks = list(n.blocks())
            if isinstance(c, bool):
                res = self.run_block(blocks[0] if c else blocks[1], env, [])
            else:
                saved = dict(self.store)
                dead_a = dead_b = False
                try:
                    ra = self.run_block(blocks[0], env, [])
                except Dead:
                    dead_a, ra = True, None
                sa = self.store
                self.store = dict(saved)
                try:
                    rb = self.run_block(blocks[1], env, [])
                except Dead:
                    dead_b, rb = True, None
                sb = self.store
                if dead_a and dead_b:
                    raise Dead()
                if dead_a:
                    self.store, res = sb, rb
                elif dead_b:
                    self.store, res = sa, ra
                else:
                    self.store = self.merge_store(c, sa, sb)
                    res = [self.merge(c, x, y) for x, y in zip(ra, rb)]
            for o, r in zip(outs, res):
                env[o] = r
            return
        if k == "prim::Loop":
            self.loop(n, env, ins, outs)
            return
        if k == "prim::RaiseException":
            raise Dead()
        h = HANDLERS.get(k)
        if h is not None:
            r = h(self, n, ins)
        elif k.startswith("aten::"):
            r = self.aten(n, k[6:], ins)
        else:
            raise ConvertError(f"unsupported node {k}: {src(n)}")
        if len(outs) == 1:
            env[outs[0]] = r
        elif len(outs) > 1:
            for o, x in zip(outs, r):
                env[o] = x

    def loop(self, n, env, ins, outs):
        """Unrolled. Once the continue flag is a run-time value, the body keeps running on the 'still looping'
        trajectory (so counters stay static) and each iteration's results and writes count only where `active`."""
        trip, cond, carried = ins[0], ins[1], list(ins[2:])
        body = list(n.blocks())[0]
        if isinstance(trip, Sym):
            raise ConvertError("loop with a data-dependent trip count: " + src(n))
        active = self.cond_value(cond)
        uses = [len(o.uses()) > 0 for o in outs]   # outputs nobody reads after the loop need no merging
        traj = list(carried)          # values as if every earlier iteration had run
        out = list(carried)           # values the loop actually leaves
        go = active                   # trajectory's own continue flag
        i = 0
        while i < trip:
            if go is False or active is False:
                break
            if i > 10 ** 5:
                raise ConvertError("loop runs too long: " + src(n))
            if active is True:
                res = self.run_block(body, env, [i] + traj)
                active = go = self.cond_value(res[0])
                traj = out = list(res[1:])
            else:
                saved = dict(self.store)
                try:
                    res = self.run_block(body, env, [i] + traj)
                except Dead:
                    raise ConvertError("raise inside a masked loop iteration: " + src(n))
                self.store = self.merge_store(active, self.store, saved)
                out = [self.merge(active, x, y) if used else x for x, y, used in zip(res[1:], out, uses)]
                traj = list(res[1:])
                go = self.cond_value(res[0])
                if go is not False:
                    active = active & (go if not isinstance(go, bool) else torch.tensor(go))
            i += 1
        for o, x in zip(outs, out):
            env[o] = x

    def constant(self, n):
        o = n.output()
        if not n.hasAttribute("value"):
            return None
        kind = n.kindOf("value")
        if kind == "t":
            key = str(id(n))
            t = n.t("value")
            return self.fresh(t.clone())
        v = o.toIValue()
        if isinstance(v, torch.device) or isinstance(v, torch.dtype):
            return v
        if isinstance(v, list):
            return list(v)
        return v

    # ------------------------------------------------------------------ aten
    def aten(self, n, name, ins):
        out_t = n.output().type() if len(list(n.outputs())) == 1 else None
        tensor_in = any(isinstance(v, Ref) or (isinstance(v, LRef)) for v in ins) or \
            any(isinstance(v, (list, tuple)) and any(isinstance(e, Ref) for e in v) for v in ins)
        out_kind = out_t.kind() if out_t is not None else ""
        if out_kind in ("FloatType", "IntType", "BoolType", "NumberType") and not tensor_in:
            return self.scalar(n, name, ins)
        if name.endswith("_") and not name.startswith("__") and name not in ("copy_", "fill_", "zero_"):
            # in-place tensor op: functional op, then write back into the destination
            dst = ins[0]
            if not isinstance(dst, Ref):
                raise ConvertError(f"in-place {name} on a non-tensor")
            val = self.call(n, name[:-1], ins, functional_of=True)
            self.write(dst, val)
            return dst
        if name in VIEWS:
            return VIEWS[name](self, ins)
        r = self.call(n, name, ins)
        if isinstance(r, torch.Tensor):
            return self.fresh(r)
        if isinstance(r, (list, tuple)) and all(isinstance(x, torch.Tensor) for x in r):
            return type(r)(self.fresh(x) for x in r)
        return r

    def call(self, n, name, ins, functional_of=False):
        schema = n.schema()
        if schema == "(no schema)":
            raise ConvertError(f"aten::{name} without schema")
        fs = torch._C.parse_schema(schema)
        pos, kw, named = [], {}, {}
        # a run-time TorchScript scalar in a `Scalar` slot of a tensor op: the kernel casts it to the op's dtype
        # first (a double on a float32 tensor is rounded to float32), so pass it as a 0-dim tensor of that dtype
        tdt = None
        for a, v in zip(fs.arguments, ins):
            if isinstance(v, Ref):
                tdt = self.mat(v).dtype
                break
        for a, v in zip(fs.arguments, ins):
            x = self.arg(v)
            if isinstance(v, Sym):
                at = str(a.type)
                if at.startswith(("Scalar", "number", "Optional[number]", "Optional[Scalar]")):
                    if tdt is not None:
                        if tdt.is_floating_point:
                            x = x.to(tdt)
                        elif v.ty == "float":
                            x = x.to(torch.get_default_dtype())
                        elif tdt == torch.bool and v.ty == "int":
                            x = x.to(i64)
                        else:
                            x = x.to(tdt) if v.ty != "bool" or tdt == torch.bool else x
                elif at not in ("Tensor", "Tensor?"):
                    raise ConvertError(f"aten::{name}: run-time value for argument {a.name} ({at}): {src(n)}")
            named[a.name] = x
            if a.kwarg_only:
                kw[a.name] = x
            else:
                pos.append(x)
        packet = getattr(torch.ops.aten, name)
        over = fs.overload_name or "default"
        if not functional_of and not any(self.has_sym(v) for v in ins) and hasattr(packet, over):
            try:
                return getattr(packet, over)(*pos, **kw)
            except (RuntimeError, TypeError):
                pass
        try:
            return packet(*pos, **kw)
        except Exception:
            pass
        try:   # e.g. add.Scalar(self, other, alpha) -> add.Tensor(self, other, *, alpha)
            return packet(named.pop("self"), **named) if "self" in named else packet(**named)
        except Exception as e:
            raise ConvertError(f"aten::{name} [{schema}] args {[type(p).__name__ + (str(tuple(p.shape)) + str(p.dtype) if isinstance(p, torch.Tensor) else '') for p in pos]}: {src(n)}") from None

    # ------------------------------------------------------------------ TorchScript scalars
    def scalar(self, n, name, ins):
        oty = {"FloatType": "float", "IntType": "int", "BoolType": "bool", "NumberType": None}[n.output().type().kind()]
        dyn = any(isinstance(v, Sym) for v in ins)
        if dyn and name in ("__and__", "__or__"):
            # a static operand decides it (this is what bounds `while i < n and flag` loops)
            for v in ins:
                if not isinstance(v, Sym):
                    if name == "__and__" and not v:
                        return False
                    if name == "__or__" and v:
                        return True
        if not dyn:
            return static_scalar(name, ins, n)
        if oty is None:
            oty = "float" if any(sty(v) == "float" for v in ins) else "int"
        f = SCALAR_DYN.get(name)
        if f is None:
            raise ConvertError(f"scalar op aten::{name} on a run-time value")
        return f(ins, oty)

    # ------------------------------------------------------------------ entry
    def init_store(self, state: Dict[str, torch.Tensor]):
        self.store, self.nsid = {}, 0
        for k, b in self.buffers.items():
            self.store["buf:" + k] = state[k] if k in state else b.detach()

    def run(self, meth, obs=None):
        g = self.graphs[meth]
        env = {}
        args = [Mod(self.ts, "")]
        if obs is not None:
            args.append(self.fresh(obs))
        try:
            res = self.run_block(g, env, args)
        except Dead:
            raise ConvertError(f"{meth} always raises")
        return res[0] if res else None


def src(n):
    try:
        return n.sourceRange().split("\n")[0][:200] + " | " + str(n).split("\n")[0][:160]
    except Exception:
        return str(n).split("\n")[0][:160]


# ---------------------------------------------------------------------- handlers
def h_getattr(I: Interp, n, ins):
    m = ins[0]
    name = n.s("name")
    if not isinstance(m, Mod):
        raise ConvertError("GetAttr on a non-module")
    path = f"{m.path}.{name}" if m.path else name
    v = getattr(m.m, name)
    if isinstance(v, torch.jit.ScriptModule) or isinstance(v, torch.nn.Module):
        return Mod(v, path)
    if isinstance(v, torch.Tensor):
        if path in I.buffers:
            return Ref("buf:" + path)
        # parameter: constant
        if path not in I.const_cache:
            I.const_cache[path] = v.detach()
        return I.fresh(I.const_cache[path])
    if isinstance(v, list):
        return list(v)
    return v


def h_list(I, n, ins):
    sid = I.new_sid()
    I.store[sid] = tuple(ins)
    return LRef(sid)


def h_tuple(I, n, ins):
    return tuple(ins)


def h_tuple_unpack(I, n, ins):
    return list(ins[0])


def h_list_unpack(I, n, ins):
    return I.lst(ins[0])


def h_uninit(I, n, ins):
    return UNINIT


def h_ident(I, n, ins):
    return ins[0]


def h_getitem(I, n, ins):
    l, i = ins
    if isinstance(i, Sym):
        raise ConvertError("list index computed at run time: " + src(n))
    if isinstance(l, (LRef, list, tuple)):
        return I.lst(l)[i]
    raise ConvertError(f"__getitem__ on {type(l)}")


def h_setitem(I, n, ins):
    l, i, v = ins
    if isinstance(i, Sym) or not isinstance(l, LRef):
        raise ConvertError("_set_item")
    e = list(I.store[l.sid])
    e[i] = v
    I.store[l.sid] = tuple(e)
    return l


def h_len(I, n, ins):
    v = ins[0]
    if isinstance(v, Ref):
        return int(I.mat(v).shape[0])
    return len(I.lst(v))


def h_tolist(I, n, ins):
    t = I.mat(ins[0])
    dim = ins[1]
    ety = {"float": "float", "int": "int", "bool": "bool"}
    tt = t.to(f64) if t.is_floating_point() else (t.to(i64) if t.dtype != torch.bool else t)
    ty = "float" if t.is_floating_point() else ("bool" if t.dtype == torch.bool else "int")

    def build(x, d):
        if d == 0:
            return Sym(x, ty)
        sid = I.new_sid()
        I.store[sid] = tuple(build(x[j], d - 1) for j in range(x.shape[0]))
        return LRef(sid)
    return build(tt, t.dim())


def h_item(I, n, ins):
    t = I.mat(ins[0])
    if t.is_floating_point():
        return Sym(t.reshape(()).to(f64), "float")
    if t.dtype == torch.bool:
        return Sym(t.reshape(()), "bool")
    return Sym(t.reshape(()).to(i64), "int")


def h_Float(I, n, ins):
    v = ins[0]
    if isinstance(v, Ref):
        return h_item(I, n, [v]) if I.mat(v).is_floating_point() else Sym(I.mat(v).reshape(()).to(f64), "float")
    if isinstance(v, Sym):
        return Sym(v.t.to(f64), "float")
    if isinstance(v, str):
        return float(v)
    return float(v)


def h_Int(I, n, ins):
    v = ins[0]
    if isinstance(v, Ref):
        t = I.mat(v).reshape(())
        return Sym(t.to(i64) if not t.is_floating_point() else torch.trunc(t).to(i64), "int")
    if isinstance(v, Sym):
        return Sym(v.t.to(i64) if v.ty != "float" else torch.trunc(v.t).to(i64), "int")
    return int(v)


def h_Bool(I, n, ins):
    v = ins[0]
    if isinstance(v, Ref):
        t = I.mat(v).reshape(())
        return Sym(t != 0 if t.dtype != torch.bool else t, "bool")
    if isinstance(v, Sym):
        return Sym(v.t != 0 if v.ty != "bool" else v.t, "bool")
    return bool(v)


def h_tensor(I, n, ins):
    data, dtype, device = ins[0], ins[1], ins[2]
    if isinstance(data, Ref):
        t = I.mat(data).clone()
        return I.fresh(t.to(dtype) if dtype is not None else t)

    def conv(x):
        if isinstance(x, (LRef, list, tuple)):
            return torch.stack([conv(e) for e in I.lst(x)])
        return as_t(x)
    t = conv(data)
    if dtype is None:
        if t.dtype == f64:
            t = t.to(torch.get_default_dtype())
    else:
        t = t.to(dtype)
    return I.fresh(t)


def h_equal(I, n, ins):
    a, b = I.mat(ins[0]), I.mat(ins[1])
    if a.shape != b.shape:
        return False
    return Sym(torch.all(a == b), "bool")


def h_copy_(I, n, ins):
    dst, src = ins[0], ins[1]
    t = I.arg(src)
    if not isinstance(t, torch.Tensor):
        t = as_t(t)
    I.write(dst, t.to(I.mat(dst).dtype))
    return dst


def h_fill_(I, n, ins):
    dst, v = ins
    d = I.mat(dst)
    if isinstance(v, Ref):
        t = I.mat(v).to(d.dtype).expand(d.shape)
    elif isinstance(v, Sym):
        t = v.t.to(d.dtype).expand(d.shape)
    else:
        t = torch.full_like(d, v)
    I.write(dst, t)
    return dst


def h_zero_(I, n, ins):
    dst = ins[0]
    I.write(dst, torch.zeros_like(I.mat(dst)))
    return dst


def h_full_like(I, n, ins):
    x, v = I.mat(ins[0]), ins[1]
    dt = ins[2] if len(ins) > 2 and ins[2] is not None else x.dtype
    if isinstance(v, Sym):
        return I.fresh(v.t.to(dt).expand(x.shape).clone())
    return I.fresh(torch.full_like(x, v, dtype=dt))


def h_static_info(I, n, ins):
    k = n.kind()
    v = ins[0]
    if k == "prim::dtype":
        return I.mat(v).dtype
    if k == "prim::device":
        return I.mat(v).device
    if k == "aten::dim":
        return I.mat(v).dim()
    if k == "aten::size":
        t = I.mat(v)
        if len(ins) > 1:
            return int(t.shape[ins[1]])
        return list(t.shape)
    raise ConvertError(k)


def h_is(I, n, ins):
    a, b = ins
    r = (a is None) == (b is None) if (a is None or b is None) else a is b
    return r if n.kind() == "aten::__is__" else not r


def h_contains(I, n, ins):
    l, v = ins
    if isinstance(v, Sym):
        raise ConvertError("__contains__ on a run-time value")
    return v in I.lst(l)


def h_format(I, n, ins):
    return "<format>"


def h_range_length(I, n, ins):
    lo, hi, step = ins
    if step > 0:
        return max(0, (hi - lo + step - 1) // step)
    return max(0, (lo - hi - step - 1) // (-step))


def h_derive_index(I, n, ins):
    idx, start, step = ins
    return start + idx * step


def h_minmax(I, n, ins):
    """prim::max / prim::min: binary (a > b ? a : b) or over a list (first element kept unless strictly beaten)."""
    is_max = n.kind() == "prim::max"
    if len(ins) == 1:
        items = I.lst(ins[0])
    else:
        items = list(ins)
    if len(items) == 1 and len(ins) == 1:
        return items[0]
    if len(ins) == 2:
        a, b = ins
        return pick(a, b, is_max, binary=True)
    r = items[0]
    for x in items[1:]:
        r = pick(r, x, is_max, binary=False)
    return r


def pick(a, b, is_max, binary):
    """binary: max(a,b) = a > b ? a : b; list step: r = x if x > r else r (r = a, x = b)."""
    if isinstance(a, Ref) or isinstance(b, Ref):
        raise ConvertError("prim::max on tensors")
    if not isinstance(a, Sym) and not isinstance(b, Sym):
        if binary:
            return (a if a > b else b) if is_max else (a if a < b else b)
        return (b if b > a else a) if is_max else (b if b < a else a)
    ty = "float" if "float" in (sty(a), sty(b)) else "int"
    ta, tb = as_t(a, ty), as_t(b, ty)
    if binary:
        c = ta > tb if is_max else ta < tb
        return Sym(torch.where(c, ta, tb), ty)
    c = tb > ta if is_max else tb < ta
    return Sym(torch.where(c, tb, ta), ty)


def h_abs(I, n, ins):
    v = ins[0]
    if isinstance(v, Sym):
        return Sym(torch.abs(v.t), v.ty)
    if isinstance(v, Ref):
        return I.fresh(torch.abs(I.mat(v)))
    return abs(v)


def h_gru_cell(I, n, ins):
    x, hx, w_ih, w_hh, b_ih, b_hh = [I.arg(v) for v in ins]
    gi = torch.nn.functional.linear(x, w_ih, b_ih).chunk(3, 1)
    gh = torch.nn.functional.linear(hx, w_hh, b_hh).chunk(3, 1)
    r = torch.sigmoid(gh[0] + gi[0])
    z = torch.sigmoid(gh[1] + gi[1])
    nn_ = torch.tanh(gi[2] + gh[2] * r)
    return I.fresh((hx - nn_) * z + nn_)


def v_select(I, ins):
    r, d, i = ins
    if isinstance(i, Sym):
        raise ConvertError("select with a run-time index")
    return Ref(r.sid, r.views + (("select", d, i),))


def v_slice(I, ins):
    r, d, s, e, st = ins
    if any(isinstance(x, Sym) for x in (s, e, st)):
        raise ConvertError("slice with run-time bounds")
    return Ref(r.sid, r.views + (("slice", d, s, e, st),))


def v_reshape(I, ins):
    r, shp = ins
    shp = I.lst(shp) if not isinstance(shp, list) else shp
    if any(isinstance(x, Sym) for x in shp):
        raise ConvertError("reshape to a run-time shape")
    t = I.mat(r)
    return Ref(r.sid, r.views + (("reshape", tuple(t.reshape(shp).shape)),))


def v_unsqueeze(I, ins):
    r, d = ins
    return Ref(r.sid, r.views + (("unsqueeze", d),))


def v_squeeze(I, ins):
    r = ins[0]
    d = ins[1] if len(ins) > 1 else None
    return Ref(r.sid, r.views + (("reshape", tuple((I.mat(r).squeeze(d) if d is not None else I.mat(r).squeeze()).shape)),))


def v_expand(I, ins):
    r, shp = ins[0], ins[1]
    shp = I.lst(shp) if not isinstance(shp, list) else shp
    t = I.mat(r)
    return Ref(r.sid, r.views + (("expand", tuple(t.expand(shp).shape)),))


def v_expand_as(I, ins):
    r, o = ins
    return Ref(r.sid, r.views + (("expand", tuple(I.mat(o).shape)),))


VIEWS = {"select": v_select, "slice": v_slice, "reshape": v_reshape, "view": v_reshape, "unsqueeze": v_unsqueeze,
         "squeeze": v_squeeze, "expand": v_expand, "expand_as": v_expand_as}

HANDLERS = {
    "prim::GetAttr": h_getattr, "prim::ListConstruct": h_list, "prim::TupleConstruct": h_tuple,
    "prim::TupleUnpack": h_tuple_unpack, "prim::ListUnpack": h_list_unpack, "prim::Uninitialized": h_uninit,
    "prim::unchecked_cast": h_ident, "aten::__getitem__": h_getitem, "aten::_set_item": h_setitem,
    "aten::len": h_len, "prim::tolist": h_tolist, "aten::item": h_item, "aten::Float": h_Float, "aten::Int": h_Int,
    "aten::Bool": h_Bool, "aten::tensor": h_tensor, "aten::equal": h_equal, "aten::copy_": h_copy_,
    "aten::fill_": h_fill_, "aten::zero_": h_zero_, "aten::full_like": h_full_like, "prim::dtype": h_static_info,
    "prim::device": h_static_info, "aten::dim": h_static_info, "aten::size": h_static_info, "aten::__is__": h_is,
    "aten::__isnot__": h_is, "aten::__contains__": h_contains, "aten::format": h_format,
    "aten::__range_length": h_range_length, "aten::__derive_index": h_derive_index, "prim::max": h_minmax,
    "prim::min": h_minmax, "prim::abs": h_abs, "aten::gru_cell": h_gru_cell,
}


# ---------------------------------------------------------------------- scalar ops
def static_scalar(name, ins, n):
    a = ins
    if name == "add": return a[0] + a[1]
    if name == "sub": return a[0] - a[1]
    if name == "mul": return a[0] * a[1]
    if name == "div": return a[0] / a[1]
    if name == "floordiv": return a[0] // a[1]
    if name == "remainder": return a[0] % a[1]
    if name == "neg": return -a[0]
    if name == "gt": return a[0] > a[1]
    if name == "lt": return a[0] < a[1]
    if name == "ge": return a[0] >= a[1]
    if name == "le": return a[0] <= a[1]
    if name == "eq": return a[0] == a[1]
    if name == "ne": return a[0] != a[1]
    if name == "__and__": return a[0] and a[1]
    if name == "__or__": return a[0] or a[1]
    if name == "__not__": return not a[0]
    if name == "sqrt": return math.sqrt(a[0])
    if name == "cos": return math.cos(a[0])
    if name == "sin": return math.sin(a[0])
    if name == "asin": return math.asin(a[0])
    if name == "atan2": return math.atan2(a[0], a[1])
    if name == "abs": return abs(a[0])
    raise ConvertError(f"static scalar aten::{name}")


def _bin(f, cast_float=False):
    def g(ins, oty):
        ty = "float" if (cast_float or any(sty(v) == "float" for v in ins)) else ("int" if any(sty(v) == "int" for v in ins) else "bool")
        a, b = as_t(ins[0], ty), as_t(ins[1], ty)
        return Sym(f(a, b), oty)
    return g


def _cmp(f):
    def g(ins, oty):
        ty = "float" if any(sty(v) == "float" for v in ins) else ("int" if any(sty(v) == "int" for v in ins) else "bool")
        return Sym(f(as_t(ins[0], ty), as_t(ins[1], ty)), "bool")
    return g


def _un(f, out_float=True):
    def g(ins, oty):
        return Sym(f(as_t(ins[0], "float" if out_float else None)), oty)
    return g


SCALAR_DYN = {
    "add": _bin(torch.add), "sub": _bin(torch.sub), "mul": _bin(torch.mul), "div": _bin(torch.div, cast_float=True),
    "neg": lambda ins, oty: Sym(-as_t(ins[0]), oty),
    "gt": _cmp(torch.gt), "lt": _cmp(torch.lt), "ge": _cmp(torch.ge), "le": _cmp(torch.le), "eq": _cmp(torch.eq),
    "ne": _cmp(torch.ne),
    "__and__": lambda ins, oty: Sym(as_t(ins[0], "bool") & as_t(ins[1], "bool"), "bool"),
    "__or__": lambda ins, oty: Sym(as_t(ins[0], "bool") | as_t(ins[1], "bool"), "bool"),
    "__not__": lambda ins, oty: Sym(~as_t(ins[0], "bool"), "bool"),
    "sqrt": _un(torch.sqrt), "cos": _un(torch.cos), "sin": _un(torch.sin), "asin": _un(asin_d),
    "atan2": lambda ins, oty: Sym(atan2_d(as_t(ins[0], "float"), as_t(ins[1], "float")), "float"),
    "abs": lambda ins, oty: Sym(torch.abs(as_t(ins[0])), oty),
}


# ---------------------------------------------------------------------- common subexpressions
_IMPURE = ("rand", "normal", "bernoulli", "dropout", "empty", "uniform", "multinomial", "setitem", "set_", "copy_",
           "manual_seed", "item", "tolist", "numpy")


class CSE(torch.overrides.TorchFunctionMode):
    """Within one step: a pure torch call with the same function and identical arguments (tensors by identity, numbers
    by exact value) returns the earlier result. Every tensor here is immutable (writes are functional), so identity is
    value. Keeps the interpreter's graph from repeating e.g. the same backfill check once per net."""

    def __init__(self):
        super().__init__()
        self.memo, self.keep = {}, []

    def key(self, x):
        if isinstance(x, torch.Tensor):
            return ("t", id(x))
        if isinstance(x, bool):
            return ("b", x)
        if isinstance(x, int):
            return ("i", x)
        if isinstance(x, float):
            return ("f", repr(x))
        if isinstance(x, (list, tuple)):
            return (type(x).__name__,) + tuple(self.key(e) for e in x)
        if isinstance(x, dict):
            return ("d",) + tuple((k, self.key(v)) for k, v in sorted(x.items()))
        if x is None or isinstance(x, (str, torch.dtype, torch.device, torch.layout, torch.memory_format)):
            return ("o", x)
        raise KeyError

    def __torch_function__(self, func, types, args=(), kwargs=None):
        kwargs = kwargs or {}
        name = getattr(func, "__name__", "")
        if name.endswith("_") or "out" in kwargs or any(p in name for p in _IMPURE):
            return func(*args, **kwargs)
        try:
            k = (func, self.key(args), self.key(kwargs))
        except KeyError:
            return func(*args, **kwargs)
        r = self.memo.get(k)
        if r is None:
            r = func(*args, **kwargs)
            self.memo[k] = r
            self.keep.append((args, kwargs))
        return r


# ---------------------------------------------------------------------- the stateless function
class GenericPolicy(torch.nn.Module):
    """(obs, state, reset) -> (action, state_next), from any TorchScript policy the interpreter can read."""

    def __init__(self, ts, probe_obs: List[torch.Tensor]):
        super().__init__()
        object.__setattr__(self, "I", Interp(ts))
        I = self.I
        for p in ts.parameters():
            p.requires_grad_(False)
        # discover the state: every buffer reset() or forward() writes (dry runs on probe observations)
        with torch.no_grad():
            I.init_store({})
            I.run("reset")
            for x in probe_obs:
                I.run("forward", x)
        self.keys = sorted(I.written)
        self.shapes = {k: tuple(I.buffers[k].shape) for k in self.keys}
        self.dtypes = {k: I.buffers[k].dtype for k in self.keys}
        self.init_state = {k: I.buffers[k].detach().clone() for k in self.keys}

    def step(self, obs, S: Dict[str, torch.Tensor], reset):
        with CSE():
            return self._step(obs, S, reset)

    def _step(self, obs, S: Dict[str, torch.Tensor], reset):
        I = self.I
        I.init_store(S)
        # reset(): run it, keep its writes only where reset is set
        before = dict(I.store)
        I.run("reset")
        I.store = I.merge_store(reset, I.store, before)
        a = I.run("forward", obs)
        out = {k: I.store["buf:" + k] for k in self.keys}
        return I.mat(a), out

    def pack(self, S):
        return torch.cat([S[k].reshape(-1).to(torch.float32) for k in self.keys])

    def unpack(self, flat):
        S, o = {}, 0
        for k in self.keys:
            n = 1
            for d in self.shapes[k]:
                n *= d
            S[k] = flat[o:o + n].reshape(self.shapes[k]).to(self.dtypes[k])
            o += n
        return S

    def forward(self, obs, state, reset):
        a, S = self.step(obs, self.unpack(state), reset[0])
        return a, self.pack(S)
