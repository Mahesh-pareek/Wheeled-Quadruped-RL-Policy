import argparse
from pathlib import Path

from export import export


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--references", type=Path, default=Path("references"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    ref = args.references / "it21"
    for tau in (4.0, 20.0):
        for turn_gain in (6, 18, 24):
            name = f"it21_scheduled6_{turn_gain}_tau{int(tau)}"
            print(export(ref / "model_1400.pt", ref / "params", args.out / name,
                symmetry=0.5, gain=6, tau_i=tau, turn_gain=turn_gain), flush=True)


if __name__ == "__main__":
    main()
