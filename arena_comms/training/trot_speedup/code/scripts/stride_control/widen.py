"""widen.py IN.pt OUT.pt 1024,512,256 [--jitter 1e-3] [--seed 0]

Function-preserving widening (Net2WiderNet) of a Stride checkpoint's actor and critic MLPs, to warm-start a bigger net
(gate_stage.sh ft with STRIDE_HIDDEN set to the same dims). Each new hidden unit copies a random existing unit of its
layer (incoming weights and bias); the outgoing weights of every original unit are divided by its number of copies, so
the network computes the same function. --jitter adds N(0, jitter * |w|_rms) to the copies' incoming weights so the
copies can separate under training (exact copies would get identical gradients forever); the action change it causes
is printed. The optimizer state and the regularizer teacher are dropped (a warm start reloads only actor and critic, and
the regularizer's anchor teacher becomes a copy of the widened actor).
"""
import argparse

import torch


def widen_mlp(sd, prefix, dims, gen, jitter):
    lin = sorted({int(k.split(".")[1]) for k in sd if k.startswith(prefix + "mlp.") and k.endswith(".weight")})
    assert len(lin) == len(dims) + 1, f"{prefix}: {len(lin) - 1} hidden layers, asked for {len(dims)}"
    out = dict(sd)
    prev_map = None                     # for the previous hidden layer: new unit -> original unit, and copy counts
    for li, idx in enumerate(lin):
        W = sd[f"{prefix}mlp.{idx}.weight"].clone(); b = sd[f"{prefix}mlp.{idx}.bias"].clone()
        if prev_map is not None:        # incoming side: expand columns, split by copy counts
            m, cnt = prev_map
            W = W[:, m] / cnt[m].unsqueeze(0)
        if li < len(dims):              # outgoing side of this hidden layer: add units
            old, new = W.shape[0], dims[li]
            assert new >= old, f"{prefix} layer {li}: {new} < {old}"
            extra = torch.randint(0, old, (new - old,), generator=gen)
            m = torch.cat([torch.arange(old), extra])
            cnt = torch.bincount(m, minlength=old).float()
            Wn, bn = W[m].clone(), b[m].clone()
            if jitter > 0 and new > old:
                rms = W.pow(2).mean().sqrt()
                Wn[old:] += torch.randn(Wn[old:].shape, generator=gen) * jitter * rms
            W, b = Wn, bn
            prev_map = (m, cnt)
        out[f"{prefix}mlp.{idx}.weight"] = W.contiguous(); out[f"{prefix}mlp.{idx}.bias"] = b.contiguous()
    return out


def mlp_forward(sd, prefix, x):
    lin = sorted({int(k.split(".")[1]) for k in sd if k.startswith(prefix + "mlp.") and k.endswith(".weight")})
    for i, idx in enumerate(lin):
        x = x @ sd[f"{prefix}mlp.{idx}.weight"].T + sd[f"{prefix}mlp.{idx}.bias"]
        if i < len(lin) - 1:
            x = torch.nn.functional.elu(x)
    return x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("dims")
    ap.add_argument("--jitter", type=float, default=1e-3); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    dims = [int(v) for v in a.dims.split(",")]
    ck = torch.load(a.inp, map_location="cpu", weights_only=False)
    gen = torch.Generator().manual_seed(a.seed)
    new = {k: v for k, v in ck.items() if k not in ("optimizer_state_dict", "stride_teacher")}
    for g in ("actor_state_dict", "critic_state_dict"):
        new[g] = widen_mlp(ck[g], "", dims, gen, a.jitter)
        n_in = ck[g]["mlp.0.weight"].shape[1]
        x = torch.randn(4096, n_in, generator=gen) * 0.5
        d0 = (mlp_forward(ck[g], "", x) - mlp_forward(widen_mlp(ck[g], "", dims, torch.Generator().manual_seed(a.seed), 0.0), "", x)).abs().max()
        d = (mlp_forward(ck[g], "", x) - mlp_forward(new[g], "", x)).abs().max()
        n = sum(v.numel() for k, v in new[g].items() if k.startswith("mlp."))
        print(f"{g}: dims {dims}, params {n:,}; max |out diff| no jitter {float(d0):.2e}, with jitter {float(d):.2e}")
    new["iter"] = 0
    torch.save(new, a.out)
    print("saved", a.out)


if __name__ == "__main__":
    main()
