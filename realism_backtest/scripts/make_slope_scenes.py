"""Write the tilted-floor scenes the steep-slope cases use, from the flat scene.
usage: python make_slope_scenes.py <scene_flat.xml> <out_dir>
up/down: floor pitched about y (the robot drives +x uphill for 'up'); cross: floor rolled about x."""
import math, sys
import xml.etree.ElementTree as ET
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

def write(name, quat):
    tree = ET.parse(src)
    tree.getroot().find(".//geom[@name='floor']").set("quat", quat)
    tree.write(out / name, encoding="unicode")

for a in (15, 20, 25, 30):
    h = math.radians(a) / 2
    write(f"scene_competition_slope_up_{a}.xml", f"{math.cos(h)} 0 {-math.sin(h)} 0")
    write(f"scene_competition_slope_down_{a}.xml", f"{math.cos(h)} 0 {math.sin(h)} 0")
for a in (15, 20, 25):
    h = math.radians(a) / 2
    write(f"scene_adv_cross_slope_{a}.xml", f"{math.cos(h)} {math.sin(h)} 0 0")
