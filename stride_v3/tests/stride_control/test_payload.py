import mujoco
import numpy as np
import torch

from iterations.stride_control.payload import box_payload_pseudo_inertia


def mass_moments(model, body_id):
    mass = model.body_mass[body_id]
    pos = model.body_ipos[body_id]
    rotation = np.empty(9)
    mujoco.mju_quat2Mat(rotation, model.body_iquat[body_id])
    rotation = rotation.reshape(3, 3)
    inertia = rotation @ np.diag(model.body_inertia[body_id]) @ rotation.T
    origin = inertia + mass * (np.dot(pos, pos) * np.eye(3) - np.outer(pos, pos))
    result = np.zeros((4, 4))
    result[:3, :3] = 0.5 * np.trace(origin) * np.eye(3) - origin
    result[:3, 3] = result[3, :3] = mass * pos
    result[3, 3] = mass
    return result


def test_payload_matches_mujoco_fused_rigid_box_at_all_corners():
    for x in (-0.07, 0.07):
        for y in (-0.07, 0.07):
            head = '<mujoco><compiler fusestatic="true"/><worldbody><body name="base"><freejoint/><geom type="box" size=".2 .1 .08" mass="8"/>'
            tail = '</body></worldbody></mujoco>'
            base = mujoco.MjModel.from_xml_string(head + tail)
            loaded = mujoco.MjModel.from_xml_string(head + f'<body name="payload" pos="{x} {y} .14"><geom type="box" size=".1 .08 .05" mass="5" contype="0" conaffinity="0"/></body>' + tail)
            assert loaded.nbody == base.nbody
            addition = box_payload_pseudo_inertia(torch.tensor([5.], dtype=torch.float64),
                torch.tensor([[x, y, .14]], dtype=torch.float64))[0].numpy()
            np.testing.assert_allclose(mass_moments(base, 1) + addition,
                                       mass_moments(loaded, 1), atol=2e-9, rtol=2e-8)


def test_zero_mass_does_not_modify_robot():
    assert torch.equal(box_payload_pseudo_inertia(torch.zeros(4), torch.randn(4, 3)), torch.zeros(4, 4, 4))
