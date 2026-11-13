"""Build the self-contained DHAV-1W backtester source archive."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "dist" / "xterra-dhav1w-backtester.zip"
BACKTESTER_EXCLUDES = {"examples/terrain_regression_holdout.json"}
CORE_SCRIPTS = (
    "_actuator.py", "_analytics.py", "_chase_cam.py", "_contacts.py",
    "_pose_frame.py", "_replay_recorder.py", "_rewards.py",
    "_scene_builder.py", "_scene_load.py", "_teleop_server.py",
    "_video_hud.py", "eval_policy_dhav1w.py", "scorecard_dhav1w.py",
    "sim2sim_mujoco_dhav1w.py",
)
EXTRA_FILES = (
    "docs/BACKTESTER_SPEC.md", "docs/VELOCITY_METRICS.md",
    "docs/XTERRA_SCORECARD.md", "docs/clarifs.md",
    "iterations/TEAM_BACKTEST_PROTOCOL.md", "LICENSE",
    "licenses/README.md", "licenses/MuJoCo-and-Warp-Apache-2.0.txt",
    "licenses/mjlab-Apache-2.0.txt",
)

ARCHIVE_README = """# XTerra DHAV-1W backtester bundle

This archive contains the runnable backtester, MuJoCo driver, DHAV-1W robot
assets and licenses, generated terrain scenes, pinned runtime requirements, and
the `iterations/xterra_baseline_package` reference policy.

Start with [`backtester/README.md`](backtester/README.md) for installation,
terrain and suite commands, metric retrieval, and output-file descriptions.
See [`docs/clarifs.md`](docs/clarifs.md) for the working assumptions and
unresolved organizer details behind the simulation configuration.
Run the single challenge-aligned aggregate score with
`python scripts/scorecard_dhav1w.py --policy PATH`; its formula and assumptions are in
[`docs/XTERRA_SCORECARD.md`](docs/XTERRA_SCORECARD.md).
`BUILD-MANIFEST.json` records SHA256 checksums for the packaged files.

Quick start from this directory:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backtester/requirements.txt
python -m backtester.competition_suite --profile quick --split tune
python -m backtester --policy iterations/xterra_baseline_package/final.pt \\
  --suite backtester/examples/quick_tune.json --mode nominal --seed 42 \\
  --out results/backtester/quick-tune
```
"""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _files_to_package() -> list[Path]:
    paths = []
    for path in sorted((ROOT / "backtester").rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        relative = path.relative_to(ROOT / "backtester").as_posix()
        if relative in BACKTESTER_EXCLUDES:
            continue
        if path.suffix in {".py", ".md", ".json", ".txt"}:
            paths.append(path)

    for name in CORE_SCRIPTS:
        path = ROOT / "scripts" / name
        if not path.is_file():
            raise FileNotFoundError(f"required simulator source missing: {path}")
        paths.append(path)

    for directory in (ROOT / "xterra_loco/mjlab/assets/dhav1w",
                      ROOT / "iterations/xterra_baseline_package"):
        if not directory.is_dir():
            raise FileNotFoundError(f"required backtester asset directory missing: {directory}")
        paths.extend(path for path in sorted(directory.rglob("*"))
                     if path.is_file() and "__pycache__" not in path.parts)

    for name in EXTRA_FILES:
        path = ROOT / name
        if not path.is_file():
            raise FileNotFoundError(f"required documentation/license missing: {path}")
        paths.append(path)
    return sorted(set(paths))


def build_archive(output: Path = DEFAULT_OUTPUT) -> Path:
    output = output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    prefix = "xterra-dhav1w-backtester/"
    files = _files_to_package()
    manifest = {
        "archive": "xterra-dhav1w-backtester",
        "file_count": len(files) + 2,
        "sha256": {
            path.relative_to(ROOT).as_posix(): _sha256(path)
            for path in files
        },
    }
    temp = output.with_suffix(output.suffix + ".tmp")
    with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED,
                         compresslevel=9) as archive:
        archive.writestr(prefix + "README.md", ARCHIVE_README)
        for path in files:
            archive.write(path, prefix + path.relative_to(ROOT).as_posix())
        archive.writestr(prefix + "BUILD-MANIFEST.json",
                         json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    temp.replace(output)
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT,
                        help="zip destination (default: dist/xterra-dhav1w-backtester.zip)")
    args = parser.parse_args()
    output = build_archive(args.out)
    print(f"Wrote {output}")
    print(f"Size: {output.stat().st_size / (1024 * 1024):.2f} MiB")
    print(f"SHA256: {_sha256(output)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
