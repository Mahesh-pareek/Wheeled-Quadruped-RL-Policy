"""Pre-clip request penalties using the unchanged deployment action contract."""
import torch


def requested_torque(env):
    robot=env.scene['robot'];q=robot.data.joint_pos;dq=robot.data.joint_vel
    action=env.action_manager.action.clamp(-100.,100.)
    scale=torch.tensor([.125,.25,.25,10.],device=q.device).repeat(4)
    kp=torch.tensor([40.,40.,40.,0.],device=q.device).repeat(4)
    kd=torch.tensor([1.,1.,1.,.5],device=q.device).repeat(4)
    target=action*scale+robot.data.default_joint_pos
    target=torch.where(kp>0,target,target.clamp(-45.,45.))
    return torch.where(kp>0,kp*(target-q)-kd*dq,kd*(target-dq))


def torque_request_excess(env):
    dq=env.scene['robot'].data.joint_vel
    effort=torch.tensor([40.,40.,80.,14.],device=dq.device).repeat(4)
    speed=torch.tensor([19.0315,19.0315,9.51575,45.],device=dq.device).repeat(4)
    vc=dq.clamp(-2*speed,2*speed)
    hi=torch.minimum(effort*(1-vc/speed),effort)
    lo=torch.maximum(effort*(-1-vc/speed),-effort)
    tau=requested_torque(env)
    excess=((tau-hi).clamp(min=0)+(lo-tau).clamp(min=0))/effort
    return excess.clamp(max=5.).square().sum(1)


def lateral_error(env):
    velocity=env.scene['robot'].data.root_link_lin_vel_b[:,1]
    command=env.command_manager.get_command('twist')[:,1]
    return (velocity-command).square().clamp(max=4.)


def motor_speed_margin(env):
    """Leave speed margin on all motors; wheel operating limit is40, not45.

    The torque law still uses its physical45rad/s no-load intercept. This is
    an operating-speed penalty, not a change to the simulated actuator curve.
    """
    velocity=env.scene['robot'].data.joint_vel
    limits=torch.tensor([19.0315,19.0315,9.51575,40.],device=velocity.device).repeat(4)
    return (velocity.abs()/limits-.9).clamp(min=0.,max=3.).square().sum(1)
