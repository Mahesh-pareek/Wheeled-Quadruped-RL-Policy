"""Does reset() restore a fresh load's state? Compares replays: fresh vs fresh, and used-then-reset vs fresh.

    python -I reset_check.py <final.pt> [<expert.pt> ...]
"""
import sys

import torch

sys.path.insert(0, sys.argv[0].rsplit("/", 1)[0])
from g0_timing import seq  # noqa: E402

torch.set_num_threads(1)


def replay(m):
    m.reset()
    with torch.no_grad():
        return torch.cat([m(x) for x in seq(0)])


for p in sys.argv[1:]:
    fresh = replay(torch.jit.load(p))
    again = replay(torch.jit.load(p))
    used = torch.jit.load(p); replay(used)
    after = replay(used)
    bufs = {n: b.clone() for n, b in torch.jit.load(p).named_buffers()}
    used.reset()
    left = [n for n, b in used.named_buffers() if n in bufs and not torch.equal(b, bufs[n])]
    print(p.rsplit("/", 3)[-2], f"fresh-vs-fresh {float((fresh - again).abs().max()):.3g}",
          f"reset-vs-fresh {float((after - fresh).abs().max()):.3g}",
          f"first differing step {int(((after - fresh).abs().amax(1) > 0).nonzero()[0]) if (after != fresh).any() else -1}",
          f"buffers not restored by reset(): {left[:8]}{' …' if len(left) > 8 else ''} ({len(left)})")
