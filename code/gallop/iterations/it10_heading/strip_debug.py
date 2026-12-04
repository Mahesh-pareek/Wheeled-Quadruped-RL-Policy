"""Copy a TorchScript archive without its *.debug_pkl members, then verify.

    python iterations/it10_heading/strip_debug.py <policy.pt> <final.pt>

The debug members hold source paths from the export machine. The copy must
give identical actions over 1024 stateful steps.
"""
import sys, zipfile, torch
src, dst = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_STORED) as zo:
    for info in zi.infolist():
        if info.filename.endswith(".debug_pkl"):
            continue
        zo.writestr(info, zi.read(info.filename), compress_type=zipfile.ZIP_STORED)
a, b = torch.jit.load(src), torch.jit.load(dst)
a.eval(); b.eval()
torch.manual_seed(1)
worst, n = 0.0, 0
for ep in range(4):
    a.reset(); b.reset()
    for t in range(256):
        x = torch.randn(1, 360) * 0.5
        with torch.no_grad():
            worst = max(worst, (a(x) - b(x)).abs().max().item()); n += 1
print(f"stripped -> {dst}; {n} stateful steps, max abs diff {worst}")
