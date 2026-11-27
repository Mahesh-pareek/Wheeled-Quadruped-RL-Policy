import mujoco
import pytest
import re
from pathlib import Path


def test_training_self_contact_patterns_cover_all_real_leg_collision_geoms():
    root = Path(__file__).resolve().parents[2]
    model = mujoco.MjModel.from_xml_path(str(root / "xterra_loco/mjlab/assets/dhav1w/xmls/dhav1w.xml"))
    names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, i) or "" for i in range(model.ngeom)]
    for leg in ("FL", "FR", "RL", "RR"):
        expected = {n for n in names if n.startswith(leg + "_") and "collision" in n}
        matched = {n for n in names if re.fullmatch(f"{leg}_.*_collision.*", n)}
        assert matched == expected
        assert len(matched) == 7
    source = (root / "iterations/stride_control/env_cfg.py").read_text()
    assert 'pattern=(f"{leg}_.*_collision.*",)' in source


@pytest.mark.parametrize("peer_x, expected_self_contact", [(1.0, False), (0.15, True)])
def test_robot_subtree_filter_ignores_floor_but_detects_robot_contact(peer_x, expected_self_contact):
    xml = f"""<mujoco><worldbody>
      <geom name="floor" type="plane" size="0 0 0.1"/>
      <body name="base" pos="0 0 0.05"><freejoint/>
        <geom type="sphere" size="0.01" mass="1" contype="0" conaffinity="0"/>
        <body name="wheel_body"><joint type="hinge"/>
          <geom name="wheel" type="sphere" size="0.1" mass="1"/>
        </body>
        <body name="peer_body" pos="{peer_x} 0 0"><joint type="hinge"/>
          <geom name="peer" type="sphere" size="0.1" mass="1"/>
        </body>
      </body></worldbody></mujoco>"""
    spec = mujoco.MjSpec.from_string(xml)
    common = dict(type=mujoco.mjtSensor.mjSENS_CONTACT, objtype=mujoco.mjtObj.mjOBJ_GEOM,
                  objname="wheel", intprm=[1, 2, 1])
    spec.add_sensor(name="all_contact", **common)
    spec.add_sensor(name="robot_contact", reftype=mujoco.mjtObj.mjOBJ_XBODY, refname="base", **common)
    model = spec.compile()
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    assert data.sensordata[0] > 0
    assert bool(data.sensordata[1] > 0) == expected_self_contact
