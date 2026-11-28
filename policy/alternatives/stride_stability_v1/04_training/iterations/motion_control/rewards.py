"""True-state body-motion objective and identical counterfactual telemetry."""
import math
import torch
from .math import body_motion_components


def values(env, motion):
    robot = env.scene["robot"]
    return body_motion_components(robot.data.projected_gravity_b,
        robot.data.root_link_ang_vel_b, motion, env.command_manager.get_command("base_pose"))


def corridor(env, motion):
    return values(env, motion)[1].sum(-1)


def component_metric(env, motion, index, kind):
    physical, cost, active, capped = values(env, motion)
    if kind == "cost":
        return cost[:, index]
    if kind == "active":
        return active[:, index].float()
    if kind == "capped":
        return capped[:, index].float()
    if kind == "absolute":
        return physical[:, index].abs() * (180. / math.pi if index < 2 else 1.)
    if kind == "square":
        return physical[:, index].square() * ((180. / math.pi)**2 if index < 2 else 1.)
    raise ValueError(kind)


def reward_share(env, arm):
    """Share of total absolute weighted reward rates, not a signed ratio."""
    manager = env.reward_manager
    names = manager.active_terms
    selected = ("body_motion_corridor",) if arm == "corridor" else ("flat_orientation", "ang_vel_xy")
    columns = [names.index(name) for name in selected]
    rates = manager._step_reward.abs()  # Pinned RewardManager: unscaled by dt.
    return rates[:, columns].sum(-1) / rates.sum(-1).clamp(min=1e-8)


def push_count(env):
    if not hasattr(env, "_motion_push"):
        return torch.zeros(env.num_envs, device=env.device)
    return env._motion_push["count"]


def push_event_metric(env, kind):
    if not hasattr(env, "_motion_push"):
        return torch.zeros(env.num_envs, device=env.device)
    state = env._motion_push
    # Events occur after the metrics call. Attribute the kick to the next
    # interval, before any automatic reset clears this environment's state.
    fired = (state["last_step"] == env.common_step_counter - 1).float()
    if kind == "fired":
        return fired
    if kind == "delta_v":
        return fired * state["last_delta"]
    raise ValueError(kind)
