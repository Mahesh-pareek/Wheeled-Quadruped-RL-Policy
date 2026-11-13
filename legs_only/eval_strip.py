"""Run xterra-central's eval_policy_dhav1w.py with a LONG bump strip instead of its 16 m square field.

The stock 'uneven' scene is 16 m square and the robot starts in its middle, so a 6 m/s run leaves the bumps
after about 1.3 s.  This wrapper patches scene generation (in memory only) so 'uneven:<h>' builds a strip
45 m long and 6 m wide of the same bumps (same spacing, radius and seed), written under a different file
name so the repo's own scene_uneven*.xml files are not overwritten.

    python eval_strip.py <repo> <eval args...>        e.g.  --terrain uneven --uneven-height 0.10 ...
"""
import re, runpy, sys
from pathlib import Path

repo = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(repo / "scripts"), str(repo)]
import _scene_builder as sb

_orig = sb.build_uneven_scene
def strip(noise_height=0.06, **kw):
    kw["half_extent"] = 48.0
    xml = _orig(noise_height=noise_height, **kw)
    keep = []
    for line in xml.split("\n"):
        m = re.search(r'name="bump_\d+" type="sphere" size="[^"]+" pos="([-\d.eE+]+) ([-\d.eE+]+)', line)
        if m and not (-2.0 <= float(m.group(1)) <= 45.0 and abs(float(m.group(2))) <= 3.0):
            continue
        keep.append(line)
    return "\n".join(keep)
sb.build_uneven_scene = strip
sb.uneven_scene_name = lambda h: f"scene_uneven_strip_h{int(round(h * 100)):02d}.xml"

sys.argv[0] = str(repo / "scripts" / "eval_policy_dhav1w.py")
runpy.run_path(sys.argv[0], run_name="__main__")
