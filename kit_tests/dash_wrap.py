"""Run a kit's scripts/drivelab_grass_dash.py unchanged, except for the HUD font path.

The script hard-codes Ubuntu's DejaVu font path; if that file is missing in the container,
point it at the DejaVu Sans Mono that ships inside matplotlib. Usage:
    python dash_wrap.py <kit>/scripts/drivelab_grass_dash.py <its usual arguments>
"""
import glob
import importlib.util
import os
import sys

path = sys.argv[1]
sys.argv = [path] + sys.argv[2:]
spec = importlib.util.spec_from_file_location("drivelab_grass_dash", path)
mod = importlib.util.module_from_spec(spec)
sys.modules["drivelab_grass_dash"] = mod
spec.loader.exec_module(mod)
if not os.path.exists(mod.FONT):
    import matplotlib
    ttf = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
    mod.FONT = os.path.join(ttf, "DejaVuSansMono.ttf")
    mod.FONT_B = os.path.join(ttf, "DejaVuSansMono-Bold.ttf")
    if not os.path.exists(mod.FONT):
        found = sorted(glob.glob("/usr/share/fonts/**/*.ttf", recursive=True))
        mod.FONT = mod.FONT_B = found[0]
    print(f"[dash_wrap] font -> {mod.FONT}", flush=True)
mod.main()
