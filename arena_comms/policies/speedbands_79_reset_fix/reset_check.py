import sys, torch
p = sys.argv[1]
def step(m, x):
    with torch.no_grad(): m(x)
def mk(g, vx, vy=0.0, wz=0.0, pose=0.0, shove=0.0, gyro=0.0):
    x = 0.02 * torch.randn(1, 360, generator=g)
    for k in range(6):
        x[0, 3*k:3*k+3] = torch.tensor([vx, vy, wz]); x[0, 36+3*k+2] = -1.0
        x[0, 342+3*k] = pose
    if gyro: x[0, 33] = gyro; x[0, 35] = gyro
    return x
scen = {
 "end_at_8":      lambda g, t: mk(g, min(8.0, 8.0*t/200)),
 "end_at_5_turn": lambda g, t: mk(g, 5.0, 0.0, 0.6),
 "end_at_2_yaw":  lambda g, t: mk(g, 0.3, 0.0, 1.0),
 "end_braking":   lambda g, t: mk(g, 8.0 if t < 250 else 0.0),
 "end_pose":      lambda g, t: mk(g, 1.0, pose=-0.05),
 "end_shove":     lambda g, t: mk(g, 4.5, gyro=(0.8 if t % 37 < 5 else 0.0)),
 "end_reverse":   lambda g, t: mk(g, -0.8),
 "end_side":      lambda g, t: mk(g, 3.0, 0.4),
}
bad_all = set()
for name, f in scen.items():
    m = torch.jit.load(p); m.reset(); g = torch.Generator().manual_seed(3)
    for t in range(300): step(m, f(g, t))
    m.reset(); fr = torch.jit.load(p); fr.reset(); fb = dict(fr.named_buffers())
    bad = [n for n, b in m.named_buffers() if b.shape != fb[n].shape or not torch.equal(b, fb[n])]
    bad_all |= set(bad)
    print(f"{name:14s} {len(bad)} differ {bad[:6]}")
print("ALL:", sorted(bad_all))
