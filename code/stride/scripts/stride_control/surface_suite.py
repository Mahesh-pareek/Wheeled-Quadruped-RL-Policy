"""Materialize extended surface stress cases for the team's backtester.

Sand retains the catalog's contact model and bump generator. Ice is an
explicit low-friction assumption, not an official challenge material.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import _scene_builder as scenes
from backtester.terrain_catalog import surface_profile


def build_suite(seed=9011):
    cases = []
    flat = scenes.write_scene(scenes.build_flat_scene(), "scene_stride_flat.xml")
    def add(name, model, speed, family, duration=24., payload=0., timeline=None):
        case = dict(id=name, model=model.relative_to(ROOT).as_posix(), category="stress",
            terrain_family=family, cmd_vel=[speed, 0, 0], duration_s=duration,
            payload_kg=payload, sim_timestep=.005, terminate_on_safety=True,
            coverage_bounds_m=[-255.,255.,-5.5,5.5])
        if timeline: case["command_timeline"] = timeline
        cases.append(case)
    add("nominal_fast", flat, 8., "flat", duration=20.)
    for mu in (.05,.10,.18):
        label = f"ice_mu{mu:.2f}"
        profile = dict(friction=[mu,.02,.002], solref=[.02,1.], solimp=[.95,.99,.001], roughness_m=0.)
        xml = (scenes._scene_header(label) + "  <worldbody>\n" + scenes._SCENE_LIGHT
            + scenes._surface_geom(label, profile, half_length=256., half_width=6.)
            + "  </worldbody>\n</mujoco>\n")
        path = scenes.write_scene(xml, f"scene_stride_{label}_l256.xml")
        add(label+"_cruise", path, .8, "ice", duration=12.)
        add(label+"_maneuver", path, 0., "ice", duration=16., payload=2., timeline=[
            dict(time_s=0,cmd_vel=[0,0,0]), dict(time_s=1,cmd_vel=[1.5,0,0]),
            dict(time_s=6,cmd_vel=[1.,0,.35]), dict(time_s=9.5,cmd_vel=[0,0,0])])
        add(label+"_fast", path, 8., "ice")
    profile = surface_profile("sand")
    xml = (scenes._scene_header("sand_long") + "  <worldbody>\n" + scenes._SCENE_LIGHT
        + scenes._surface_geom("sand", profile, half_length=256., half_width=6.)
        + scenes._surface_bumps(profile, half_length=256., half_width=6., seed=seed)
        + "  </worldbody>\n</mujoco>\n")
    path = scenes.write_scene(xml, f"scene_stride_sand_long_s{seed}_l256.xml")
    for speed in (5.5,8.):
        add(f"sand_long_v{speed}",path,speed,"sand")
    add("sand_long_loaded",path,5.5,"sand",payload=5.)
    return dict(name="Extended ice/sand diagnostics",schema_version=3,
        notes="Ice friction is an explicit assumption. Sand is the team's compliant-contact proxy, without granular sinkage. Course extended to keep the robot on material for the full run.",
        terrain_gate_min_pass_rate=.9,scenarios=cases)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--seed",type=int,default=9011)
    args=parser.parse_args()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(build_suite(args.seed),indent=2)+"\n")
