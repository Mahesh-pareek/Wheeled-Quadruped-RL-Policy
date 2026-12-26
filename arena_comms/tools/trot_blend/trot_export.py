"""trot_export.py: a trot training checkpoint -> a deployable trot policy.pt, by swapping its actor weights into pc-b's
trot build (Cap(Slew(TractionPolicy)), the trot net in the nominal slot), the way build_candidate.py --control does.

    python -I trot_export.py CKPT.pt TEMPLATE.pt OUT.pt [--pkg PKG_CODE_DIR] [--verify REFERENCE.pt]

- integral gain 8 is added to the checkpoint first (iterations.stride_control.policy.add_integral_gain, as build_candidate.py)
- only the 4 linear layers (actor_state_dict mlp.{0,2,4,6}) change; wrappers, cap and slew stay as in TEMPLATE
- --verify: run 2,000 stateful random steps of OUT and REFERENCE and require identical actions (use it once with the
  checkpoint REFERENCE was built from, to prove this path reproduces pc-b's export)
"""
import argparse, sys
import torch

SLOT = "p.p.baseline.nominal.core.core"


def export(ckpt, template, out, pkg):
    sys.path.insert(0, pkg)
    from iterations.stride_control.policy import add_integral_gain
    sys.path.insert(0, __file__.rsplit("/", 1)[0] if "/" in __file__ else ".")
    from blend import save_stripped
    m = torch.jit.load(template, map_location="cpu")
    mods = dict(m.named_modules())
    assert SLOT in mods, f"{SLOT} not in template"
    ckd = torch.load(ckpt, map_location="cpu", weights_only=False)
    add_integral_gain(ckd, 8.0)
    params = dict(mods[SLOT].named_parameters())
    n = 0
    with torch.no_grad():
        for k, v in ckd["actor_state_dict"].items():
            if k.startswith("mlp."):
                p = params[k[4:]]
                assert p.shape == v.shape, (k, tuple(p.shape), tuple(v.shape))
                p.copy_(v); n += 1
    assert n == 8, f"expected 8 actor tensors, copied {n}"
    save_stripped(m, out)
    return out


def same(a, b, steps=2000):
    ma, mb = torch.jit.load(a), torch.jit.load(b)
    g = torch.Generator().manual_seed(0)
    worst = 0.0
    for t in range(steps):
        x = 0.05 * torch.randn(1, 360, generator=g)
        v = 7.0 * min(1.0, t / 600)
        x[0, 0:18:3] = v
        x[0, 38:56:3] = -1.0
        with torch.no_grad():
            worst = max(worst, float((ma(x) - mb(x)).abs().max()))
    return worst


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ckpt"); ap.add_argument("template"); ap.add_argument("out")
    ap.add_argument("--pkg", default="code"); ap.add_argument("--verify")
    a = ap.parse_args()
    export(a.ckpt, a.template, a.out, a.pkg)
    if a.verify:
        d = same(a.out, a.verify)
        print("max action difference vs reference:", d)
        sys.exit(0 if d == 0.0 else 1)
    print("ok", a.out)
