import importlib
import runpy
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

if __name__ == "__main__":
    importlib.import_module(f"iterations.{sys.argv.pop(1)}.register")
    sys.argv[0] = str(REPO / "scripts" / "mjlab" / "train.py")
    runpy.run_path(sys.argv[0], run_name="__main__")
