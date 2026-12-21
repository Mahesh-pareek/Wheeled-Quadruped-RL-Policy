"""Build final.pt from nets/ and tree.py, and check it against a reference policy.

  python -I final_policy/build.py <out_dir> [--variant '{"stride": {"terrain_low": 5.5}}'] [--check submission/final.pt]
                                 [--net NAME=PATH ...]   (PATH replaces nets/NAME.pt for this build)

Writes <out_dir>/final.pt (TorchScript, debug members removed) and <out_dir>/deploy.yaml (= submission/deploy.yaml).
--check compares the actions with another policy over 3,072 stateful steps (commands 0-9 m/s with reverse, sideways,
turn, pose and gyro-shove segments) and prints the largest difference.
"""
import argparse, json, shutil, sys, zipfile
from pathlib import Path

import torch
import yaml

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P))
from tree import build  # noqa: E402

ROOT = P.parent


def strip(src: Path, dst: Path):
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_STORED) as zo:
        for info in zi.infolist():
            if not info.filename.endswith(".debug_pkl"):
                zo.writestr(info, zi.read(info.filename), compress_type=zipfile.ZIP_STORED)


def sweep(a, b) -> float:
    g = torch.Generator().manual_seed(0)
    worst = 0.0
    for ep in range(6):
        a.reset(); b.reset()
        for t in range(512):
            x = 0.02 * torch.randn(1, 360, generator=g)
            vx = 9.0 * t / 511 if ep % 2 == 0 else 9.0 * (1 - t / 511)
            vy = 0.4 if ep == 2 else 0.0
            wz = 0.5 if ep == 3 else 0.0
            if ep == 4 and t >= 400: vx = -0.8
            for k in range(6):
                x[0, 3 * k:3 * k + 3] = torch.tensor([vx, vy, wz])
                x[0, 36 + 3 * k + 2] = -1.0
                x[0, 342 + 3 * k] = -0.05 if (ep == 5 and 200 <= t < 300) else 0.0
                x[0, 342 + 3 * k + 1] = 0.0; x[0, 342 + 3 * k + 2] = 0.0
            if t % 97 < 4: x[0, 33] = 0.8; x[0, 35] = 0.8
            with torch.no_grad():
                worst = max(worst, float((a(x) - b(x)).abs().max()))
    return worst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--variant", default="{}"); ap.add_argument("--check", default="")
    ap.add_argument("--net", action="append", default=[], metavar="NAME=PATH",
                    help="use PATH in place of nets/NAME.pt (e.g. the networks the tilt estimator's training data was made with)")
    a = ap.parse_args()
    deploy = yaml.safe_load(open(ROOT / "submission/deploy.yaml"))
    consts = json.load(open(P / "clamp_consts.json"))
    nets = P / "nets"
    if a.net:
        import tempfile
        tmp = Path(tempfile.mkdtemp()); (tmp / "nets").mkdir()
        import atexit; atexit.register(shutil.rmtree, tmp, True)   # 6 Dec: temp dirs used to pile up in /tmp (disk full)
        for f in nets.iterdir(): (tmp / "nets" / f.name).symlink_to(f.resolve())
        nets = tmp / "nets"
        for kv in a.net:
            k, v = kv.split("=", 1); (nets / f"{k}.pt").unlink(missing_ok=True); shutil.copy(v, nets / f"{k}.pt")   # replace the link, never write through it
    m = torch.jit.script(build(nets, deploy, consts, json.loads(a.variant)))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    m.save(str(out / "final_debug.pt")); strip(out / "final_debug.pt", out / "final.pt"); (out / "final_debug.pt").unlink()
    shutil.copy(ROOT / "submission/deploy.yaml", out / "deploy.yaml")
    n = sum({p.data_ptr(): p.numel() for p in m.parameters()}.values())   # shared weights (tree.L) counted once
    print(f"built {out / 'final.pt'}: {n:,} parameters, variant {a.variant}")
    if a.check:
        print(f"max action difference vs {a.check} over 3,072 stateful steps: "
              f"{sweep(torch.jit.load(str(out / 'final.pt')), torch.jit.load(a.check)):.3g}")


if __name__ == "__main__":
    main()
