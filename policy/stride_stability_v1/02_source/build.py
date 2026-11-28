"""Rebuild the optional stability policy; never writes the default submission."""
import argparse, hashlib, json, shutil, sys, zipfile
from pathlib import Path
import torch
import yaml
P = Path(__file__).resolve().parent
sys.path.insert(0, str(P))
from tree import build
A = P.parent
REPO = P.parents[2]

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
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    ap.add_argument("--check", type=Path, default=A / "01_policy/final.pt")
    args = ap.parse_args()
    out = args.out.resolve()
    if out == REPO or REPO in out.parents:
        raise ValueError("Build into a separate directory outside this checkout, e.g. /tmp/stride-stability-build")
    provenance = json.loads((P / "provenance.json").read_text())
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    # Shared networks come from the repo's policy/nets/, except the three this branch replaced (gallop, slow_calm,
    # stride_sprint): this policy was built with the earlier ones, stored in v2_nets/.
    nets = out.parent / (out.name + "_nets")
    if nets.exists():
        shutil.rmtree(nets)
    nets.mkdir(parents=True)
    for name, expected in provenance["shared_networks"].items():
        src = P / "v2_nets" / name if (P / "v2_nets" / name).exists() else REPO / "policy/nets" / name
        assert sha(src) == expected, f"Shared network changed: {name}"
        shutil.copyfile(src, nets / name)
    for name, expected in provenance["candidate_actors"].items():
        assert sha(P / "actors" / name) == expected, f"Candidate actor changed: {name}"
    deploy = yaml.safe_load((A / "01_policy/deploy.yaml").read_text())
    consts = json.loads((P / "clamp_consts.json").read_text())
    torch.set_num_threads(1)
    model = torch.jit.script(build(nets, deploy, consts)).eval()
    shutil.rmtree(nets)
    model.reset()
    out.mkdir(parents=True, exist_ok=True)
    model.save(str(out / "debug.pt")); strip(out / "debug.pt", out / "final.pt")
    (out / "debug.pt").unlink()
    shutil.copyfile(A / "01_policy/deploy.yaml", out / "deploy.yaml")
    error = sweep(torch.jit.load(str(out / "final.pt")), torch.jit.load(str(args.check)))
    if error != 0.0:
        raise AssertionError(f"Rebuild differs from reference: {error}")
    result = {"stateful_replay_steps":3072,"max_action_difference":error,
              "reference_sha256":sha(args.check),"rebuilt_sha256":sha(out / "final.pt"),
              "shared_network_hashes_checked":len(provenance["shared_networks"])}
    (out / "rebuild_check.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
