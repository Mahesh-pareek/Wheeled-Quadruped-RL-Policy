"""Preserve a prior gate dataset and append versioned new-gait trajectories."""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from sim2sim_mujoco_dhav1w import term_major_from_step_major


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--parent", type=Path, required=True)
    parser.add_argument("--runs", type=Path)
    parser.add_argument("--fine-manifest", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    with np.load(args.parent, allow_pickle=False) as data:
        xs, ys = [data["x"].copy()], [data["y"].copy()]
        sizes = list(map(int, data["sizes"]))
        sources = json.loads(str(data["sources"]))
        if sum(sizes) != len(xs[0]) or len(sizes) != len(sources):
            raise ValueError("Parent trajectory provenance is inconsistent")
    seen = set()
    offset = 0
    for count in sizes:
        seen.add(hashlib.sha256(xs[0][offset:offset + count].tobytes()
                               + ys[0][offset:offset + count].tobytes()).hexdigest())
        offset += count
    skipped_duplicates = []
    for path in sorted(args.runs.glob("cases/*/streams/policy.csv")) if args.runs else []:
        match = re.search(r"mu(\d+)-(\d+)", path.parents[1].name)
        if match is None:
            raise ValueError(f"Missing friction label: {path}")
        mu = float(match[1] + "." + match[2])
        with path.open() as stream:
            rows = [row for i, row in enumerate(csv.DictReader(stream)) if i % 4 == 0]
        recorded = np.array([[float(row[f"hist_{i}"]) for i in range(360)]
                             for row in rows], dtype=np.float32)
        x = np.stack([term_major_from_step_major(row, 60, True) for row in recorded])
        y = np.full((len(x), 1), float(mu >= .3), dtype=np.float32)
        xs.append(x); ys.append(y); sizes.append(len(x))
        sources.append(dict(path=str(path.resolve().relative_to(ROOT)), sha256=digest(path),
                            label=float(mu >= .3), rows=len(x), protocol="team-derived 5ms"))
    for record in sorted(json.loads(args.fine_manifest.read_text()), key=lambda r: r["path"]):
        path = ROOT / record["path"]
        if digest(path) != record["sha256"]:
            raise ValueError(f"Fine-step trajectory changed: {path}")
        with np.load(path, allow_pickle=False) as data:
            x, y = data["x"].copy(), data["y"].copy()
        if x.shape != (record["rows"], 360) or y.shape != (len(x), 1):
            raise ValueError(f"Invalid trajectory shape: {path}")
        label = float(record.get("eligibility_label", record["job"]["mu"] >= .3))
        if label not in (0., 1.) or not np.all(y == label):
            raise ValueError(f"Inconsistent friction supervision: {path}")
        identity = hashlib.sha256(x.tobytes() + y.tobytes()).hexdigest()
        if identity in seen:
            skipped_duplicates.append(record["path"])
            continue
        seen.add(identity)
        xs.append(x); ys.append(y); sizes.append(len(x))
        sources.append(dict(path=record["path"], sha256=digest(path), label=float(y[0, 0]),
                            rows=len(x), protocol="fine-step 0.5ms"))
    x, y = np.concatenate(xs), np.concatenate(ys)
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Non-finite training data")
    np.savez_compressed(args.out, x=x, y=y, sizes=np.asarray(sizes),
                        sources=np.asarray(json.dumps(sources)))
    args.out.with_suffix(".json").write_text(json.dumps(dict(
        parent=str(args.parent), parent_sha256=digest(args.parent),
        dataset_sha256=digest(args.out), trajectories=len(sizes), samples=len(x),
        skipped_duplicate_trajectories=skipped_duplicates,
        note="Friction and explicit terrain-eligibility labels are training supervision only; trajectory holdouts are calibration, not final qualification."
    ), indent=2) + "\n")
    print(json.dumps(dict(trajectories=len(sizes), samples=len(x))))


if __name__ == "__main__":
    main()
