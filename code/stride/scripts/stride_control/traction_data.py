"""Generate labeled simulation trajectories for a proprioceptive traction gate.

Friction labels supervise training only. Deployment sees the existing 360-value
sensor/command history, never simulator material, position, or velocity truth.
"""
import argparse
import json
from pathlib import Path
from surface_suite import scenes, ROOT


def build(split):
    cases=[]
    frictions = [.04,.08,.12,.16,.4,.6,.8,1.] if split=='train' else [.06,.10,.14,.25,.5,.7,.9]
    for mu in frictions:
        profile=dict(friction=[mu,.02,.002],solref=[.02,1.],solimp=[.95,.99,.001])
        label=f"traction_{split}_mu{mu:.2f}"
        xml=(scenes._scene_header(label)+"  <worldbody>\n"+scenes._SCENE_LIGHT
            +scenes._surface_geom(label,profile,half_length=256.,half_width=6.)
            +"  </worldbody>\n</mujoco>\n")
        path=scenes.write_scene(xml,f"scene_stride_{label}.xml")
        for mass in [0.,5.]:
            cases.append(dict(id=f"{label}_load{mass}",model=path.relative_to(ROOT).as_posix(),
                cmd_vel=[8.,0,0],duration_s=20.,payload_kg=mass,payload_com_x=.07 if mass else 0,
                payload_com_y=.07 if mass else 0,payload_com_z=.14,category="stress",
                sim_timestep=.005,terminate_on_safety=True,coverage_bounds_m=[-255.,255.,-5.5,5.5]))
    return dict(name=f"Traction gate {split} trajectories",schema_version=3,scenarios=cases)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--split',choices=['train','holdout'],default='train')
    p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    args.out.write_text(json.dumps(build(args.split),indent=2)+'\n')
