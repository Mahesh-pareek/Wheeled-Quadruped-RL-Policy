"""Yield between policy ticks of the pinned, unedited evaluation driver.

The three instrumentation insertions leave MuJoCo, targets, delays, noise,
sensor filtering and teacher inference in their original order. A zero
correction must match the original serial rollout in a closed-loop test.
"""
import contextlib
import hashlib
import importlib.util
import inspect
import io
from pathlib import Path
import sys

import mujoco
import numpy as np
import torch

DRIVER_SHA = '13b1ddea2d08f2bee8ae2028385ca012d8181fb77ea56749b5e379eba528ead7'


def load_driver(root):
    root = Path(root).resolve()
    path = root / 'runtime/scripts/sim2sim_mujoco_dhav1w.py'
    assert hashlib.sha256(path.read_bytes()).hexdigest() == DRIVER_SHA, 'Driver changed: revalidate bridge'
    for folder in (path.parent, path.parent.parent):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    spec = importlib.util.spec_from_file_location('exact_eval_driver', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def generator_for(driver, hook):
    source = inspect.getsource(driver._rollout)
    replacements = [
        ('def _rollout(', 'def _training_rollout('),
        ('                actions = a.squeeze(0).cpu().numpy().astype(np.float32)',
         '                actions = a.squeeze(0).cpu().numpy().astype(np.float32)\n'
         '            _delta = yield _hook.observation(net_in, actions, data, cmd_vel)\n'
         '            actions = actions + np.asarray(_delta, dtype=np.float32)'),
        ('        tau_app = np.clip(tau_noisy, _tau_lo, _tau_hi)',
         '        tau_app = np.clip(tau_noisy, _tau_lo, _tau_hi)\n'
         '        _hook.motor(_q, _dq, tau_des, _tau_lo, _tau_hi)'),
        ('        mujoco.mj_step(model, data)',
         '        mujoco.mj_step(model, data)\n'
         '        if _hook.after_physics(data):\n'
         '            break'),
    ]
    for old, new in replacements:
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    scope = dict(driver.__dict__, _hook=hook)
    exec(compile(source, str(Path(__file__).resolve()), 'exec'), scope)
    return scope['_training_rollout']


class Geometry:
    def __init__(self, path):
        with np.load(path) as z:
            self.table, self.low, self.high = z['table'], z['lower'], z['upper']
        self.legs = np.arange(4)
        self.n = self.table.shape[-1]

    def distance(self, q):
        point = np.stack([q[1::4], q[2::4]], axis=-1)
        outside = np.maximum(self.low - point, 0) + np.maximum(point - self.high, 0)
        if outside.max() > 0:
            # Out-of-table states get no clearance credit.
            return np.zeros(4)
        xy = np.clip((point - self.low) / (self.high - self.low) * (self.n - 1), 0, self.n - 1)
        x, y = xy[:, 0], xy[:, 1]
        x0, y0 = x.astype(int), y.astype(int)
        x1, y1 = np.minimum(x0 + 1, self.n - 1), np.minimum(y0 + 1, self.n - 1)
        dx, dy = x - x0, y - y0
        t = self.table
        return ((1-dx)*(1-dy)*t[self.legs, y0, x0] + dx*(1-dy)*t[self.legs, y0, x1]
                + (1-dx)*dy*t[self.legs, y1, x0] + dx*dy*t[self.legs, y1, x1])


class ExactEnv:
    """One simulator; observations are yielded BEFORE applying each action."""
    def __init__(self, root, package, geometry, seed=1000, stop_on_failure=True):
        self.root, self.package = Path(root), Path(package)
        self.driver = load_driver(root)
        self.geometry = Geometry(geometry)
        self.rng = np.random.default_rng(seed)
        self.seed = seed
        self.stop_on_failure = stop_on_failure
        self.gen = None
        self.context = None
        self.last_delta = np.zeros(16)
        self.lambda_motor = np.full(8,3.)
        self.episode_index = 0
        self.elapsed_wall_steps = 0

    def reset(self, scenario=None, seed=None, **overrides):
        if self.gen is not None:
            self.gen.close()
        if seed is None:
            seed = int(self.rng.integers(1, 2**31-1))
        if scenario is None:
            speed = float(self.rng.choice([4.5, 6., 7., 7.5, 8.5], p=[.1,.15,.3,.3,.15]))
            loaded = bool(self.rng.random() < .4)
            scenario = dict(cmd_vel=[speed, 0., 0.], duration_s=10., payload_kg=5. if loaded else 0.,
                            payload_com_x=float(self.rng.uniform(-.07,.07)) if loaded else 0.,
                            payload_com_y=float(self.rng.uniform(-.07,.07)) if loaded else 0.,
                            friction_scale=float(self.rng.choice([.4,.7,1.], p=[.15,.2,.65])))
            scenario['braking']=str(self.rng.choice(['plateau','mirrored'],p=[.65,.35]))
            # Deliberate coverage of the loaded corners that fail in the
            # development tests, instead of relying on rare uniform draws.
            if self.rng.random()<.35:
                scenario.update(cmd_vel=[float(self.rng.choice([7.5,8.5],p=[.2,.8])),0.,0.],
                                duration_s=12.,payload_kg=5.,payload_com_x=float(self.rng.choice([-.07,.07])),
                                payload_com_y=float(self.rng.choice([-.07,.07])),
                                payload_com_z=float(self.rng.choice([.1,.17])),
                                friction_scale=float(self.rng.choice([.4,1.])),
                                braking=str(self.rng.choice(['plateau','mirrored'])))
                if self.rng.random()<.3:
                    scenario.update(push_vel_mps=float(self.rng.uniform(1.,1.6)),push_vel_start_s=6.,
                                    push_vel_dir=[1.,0.,0.] if self.rng.random()<.5 else [0.,1.,0.])
            if self.rng.random() < .25:
                scenario['impulses'] = [dict(start_s=5., duration_s=.15, force_n=100.,
                                               direction=[0., float(self.rng.choice([-1,1])), 0.])]
            if self.rng.random() < .15:
                scenario['command_timeline'] = [dict(time_s=0., cmd_vel=scenario['cmd_vel']),
                                               dict(time_s=7., cmd_vel=[0.,0.,0.])]
        scenario = dict(scenario, **overrides)
        self.loaded = scenario.get('payload_kg',0.) > 0.
        self.mirrored = scenario.get('braking','plateau') == 'mirrored'
        args = self.driver._build_parser().parse_args([
            '--model', str(self.root / 'runtime/xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml'),
            '--policy', str(self.package / 'final.pt'), '--deploy-cfg', str(self.package / 'deploy.yaml'),
            '--seed', str(seed), '--duration', str(scenario['duration_s']),
            '--cmd-vel', *map(str,scenario['cmd_vel']), '--payload-kg', str(scenario.get('payload_kg',0.)),
            '--payload-com-x', str(scenario.get('payload_com_x',0.)),
            '--payload-com-y', str(scenario.get('payload_com_y',0.)),
            '--payload-com-z', str(scenario.get('payload_com_z',.1)),
            '--friction-scale', str(scenario.get('friction_scale',1.)),
            '--sim-timestep', '.0005', '--integrator', 'rk4', '--solver', 'newton',
            '--solver-iterations', '100', '--ls-iterations', '50', '--impratio', '100',
            '--action-delay-s', '.005', '--wheel-action-delay-s', '.005',
            '--attitude-estimator', 'mahony', '--mahony-kp', '.5',
            '--sensor-noise-json', str(self.root / 'runtime/backtester/examples/sensors_hardware.json'),
            '--leg-motor-law', 'measured_p50', '--leg-braking-law', scenario.get('braking','plateau'),
        ])
        args.push_vel_mps=scenario.get('push_vel_mps')
        args.push_vel_start_s=float(scenario.get('push_vel_start_s',6.))
        args.push_vel_dir=scenario.get('push_vel_dir',[0.,1.,0.])
        with contextlib.redirect_stdout(io.StringIO()):
            ctx = self.driver.build_context(args)
        self.context = ctx
        from backtester.scenario import ScenarioRuntime
        ctx.scenario_runtime = ScenarioRuntime(ctx.model, ctx.data, scenario)
        self.previous_delta = self.last_delta = np.zeros(16)
        self.last_action, self.prev_action = np.zeros(16), np.zeros(16)
        self.motor_sums = np.zeros(5)
        self.knee_sums = np.zeros((2,4))
        self.speed_sums = np.zeros(4)
        self.frames = 0
        self.failed = False
        self.failure_reason = ''
        self.last_metrics = {}
        self.ticks = 0
        self.episode_return = 0.
        self.episode_index += 1
        self.gen = generator_for(self.driver, self)(**vars(ctx))
        with contextlib.redirect_stdout(io.StringIO()):
            self.frame = next(self.gen)
        return self.frame

    def motor(self, q, dq, desired, low, high):
        excess = np.maximum(desired-high, 0.) + np.maximum(low-desired, 0.)
        calf = excess[2::4]
        # Dense differentiable-in-behaviour surrogate + exact >5 N.m frequency.
        dense = np.mean(np.minimum(calf / 20., 4.)**2)
        frequency = np.mean(calf > 5.)
        limit = np.array([24.3,24.3,12.15,45.] * 4)
        over = np.maximum(np.abs(dq) / limit - .95, 0.)
        joints = self.context.model.jnt_range[self.context.model.dof_jntid[self.context.dof_idx]]
        legs = self.context._is_position_joint
        margin = np.minimum(q-joints[:,0], joints[:,1]-q)
        near_stop = np.mean(np.maximum(.05-margin[legs], 0.)**2) / .05**2
        self.motor_sums += [dense, frequency, np.mean(over**2), near_stop, np.mean(excess[3::4] > 1.)]
        self.knee_sums += np.stack([np.minimum(calf/20.,4.)**2,calf>5.])
        self.speed_sums += np.abs(dq[2::4])>11.5
        self.frames += 1

    def after_physics(self, data):
        if not np.isfinite(data.qpos).all() or not np.isfinite(data.qvel).all():
            self.failed = True
            self.failure_reason = 'non_finite_state'
        # The evaluator's fall test uses the newly integrated root quaternion;
        # xmat can still refer to MuJoCo's preceding kinematic evaluation.
        root_qadr = int(self.context.model.jnt_qposadr[self.context.bjid])
        rotation = self.driver._rot_from_quat(data.qpos[root_qadr+3:root_qadr+7])
        roll = np.arctan2(rotation[2,1],rotation[2,2])
        pitch = np.arcsin(np.clip(-rotation[2,0],-1.,1.))
        tilt = np.arccos(np.clip(rotation[2,2],-1.,1.))
        if max(abs(roll),abs(pitch),tilt) > np.radians(70.):
            self.failed = True
            self.failure_reason = 'fall'
        if data.ncon:
            pairs = data.contact.geom
            bodies = self.context.model.geom_bodyid
            hit = ((data.contact.dist <= 0) & (bodies[pairs[:,0]] != 0) & (bodies[pairs[:,1]] != 0))
            if hit.any():
                self.failed = True
                self.failure_reason = 'self_collision'
        return self.failed and self.stop_on_failure

    def observation(self, obs, base, data, command):
        ctx = self.context
        rot = data.xmat[ctx.base_id].reshape(3,3)
        velocity = self.driver.root_link_lin_vel_b(data, ctx.base_id, rot)
        gyro = rot.T @ data.cvel[ctx.base_id][:3]
        q, dq = data.qpos[ctx.qpos_idx], data.qvel[ctx.dof_idx]
        clearance = np.minimum(self.geometry.distance(q), self.geometry.distance(q+.025*dq))
        self.last_metrics = dict(vx=float(velocity[0]), vy=float(velocity[1]), wz=float(gyro[2]),
                                 cmd_vx=float(command[0]),
                                 clearance_min=float(clearance.min()), time=float(data.time),
                                 **dict(zip(['motor_dense','motor_fraction','overspeed','joint_stop','wheel_fraction'],
                                            self.motor_sums/max(self.frames,1))))
        # Separate each knee and each requested speed/load regime. A quiet
        # low-speed or loaded batch cannot dilute the fast unloaded constraint.
        self.last_metrics['knee_dense']=(self.knee_sums[0]/max(self.frames,1)).tolist()
        self.last_metrics['knee_fraction']=(self.knee_sums[1]/max(self.frames,1)).tolist()
        self.last_metrics['knee_speed_fraction']=(self.speed_sums/max(self.frames,1)).tolist()
        speeds=np.array([0.,4.5,6.,7.,7.5,8.5])
        self.current_group=(int(np.argmin(np.abs(speeds-float(command[0]))))*2+int(self.loaded))*2+int(self.mirrored)
        privileged = np.concatenate([velocity/8.5, gyro/4., rot[2,:], clearance/.1]).astype(np.float32)
        self.motor_sums.fill(0.)
        self.knee_sums.fill(0.)
        self.speed_sums.fill(0.)
        self.frames = 0
        self.last_action = base.copy()
        return np.concatenate([obs,base]).astype(np.float32), privileged

    def step(self, delta):
        delta = np.asarray(delta, dtype=np.float32)
        assert delta.shape == (16,) and np.isfinite(delta).all()
        self.previous_delta, self.last_delta = self.last_delta.copy(), delta.copy()
        applied_group=self.current_group
        completed = False
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                frame = self.gen.send(delta)
            except StopIteration:
                # Still collect the final interval; no extra policy inference.
                frame = self.observation(self.frame[0][:360], self.last_action,
                                         self.context.data, self.context.cmd_vel)
                completed = True
        self.frame = frame
        m = self.last_metrics
        target = float(self.context.cmd_vel[0])
        # No reward for exceeding the external command. Progress is paired with
        # lateral/yaw, attitude, actuator-request and geometry costs.
        progress = min(m['vx'],target) / 7. if target > 0 else -abs(m['vx'])/3.
        tracking = min((m['vx']-target)**2, 36.) / 9.
        attitude = float(np.sum(frame[1][6:8]**2))
        proximity = max((.035-m['clearance_min'])/.035,0.)**2
        correction_cost = np.mean(delta**2)
        roughness = np.mean((delta-self.previous_delta)**2)
        reward = (2.5*progress - .8*tracking - 2.*m['vy']**2 - .3*(m['wz']-float(self.context.cmd_vel[2]))**2
                  - 4.*attitude - float(np.mean(self.lambda_motor[:4]*(np.asarray(m['knee_fraction'])+.3*np.asarray(m['knee_dense']))))
                  - float(np.mean(self.lambda_motor[4:]*np.asarray(m['knee_speed_fraction'])))
                  - 20.*m['overspeed'] - 2.*m['joint_stop'] - 4.*proximity
                  - .05*correction_cost - .15*roughness - .2*m['wheel_fraction'])
        if self.failed:
            reward -= 30.
        self.ticks += 1
        self.episode_return += reward
        info = dict(m, constraint_group=applied_group, failed=self.failed, failure_reason=self.failure_reason, reward=reward,
                    episode_return=self.episode_return, ticks=self.ticks)
        return frame, float(reward), completed or (self.failed and self.stop_on_failure), info
