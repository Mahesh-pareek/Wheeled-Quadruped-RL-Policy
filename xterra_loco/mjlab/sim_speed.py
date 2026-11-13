"""Cheaper post-step refresh for mjlab training (measured, behaviour-preserving).

mjlab's ``ManagerBasedRlEnv.step`` calls ``sim.forward()`` once per env step, after
the decimation loop, so observations see post-integration kinematics. ``forward`` is
the FULL MuJoCo forward pass: collision detection, constraint assembly, actuation,
acceleration and the constraint solve. On this task that one call cost ~14% of the
whole env step, about as much as a full physics substep.

Observations here only need positions, velocities and position/velocity sensors.
Contact observations come from mjlab's contact sensors, updated every substep in
``scene.update``; no term reads accelerations or constraint forces after ``forward``.
The solver's warm start is written in ``mj_step``'s own integration stage, not by
``forward``, so skipping the extra solve does not change the physics trajectory.

Measured on this task, RTX 4060, mujoco-warp 3.10.0.3, mjlab 1.5.3:

* on a real post-step state, all 20 actor and critic observation terms are
  bit-identical to the full forward (with no refresh at all, gyro, gravity, base
  velocity and height scan differ);
* 0.24 ms vs 5.6 ms per call at 2048 envs.

``XT_SIM_FORWARD=full`` restores mjlab's own behaviour. Re-check the equivalence
(``scripts/mjlab/check_light_forward.py``) whenever an observation term starts
reading accelerations, constraint forces or acceleration-stage sensors
(accelerometer, force/torque, MuJoCo contact sensors read outside scene.update).
"""

from __future__ import annotations

import os

MODE = os.environ.get("XT_SIM_FORWARD", "light").strip().lower()
_installed = False


def light_forward(m, d) -> None:
    """Position + velocity stages only: kinematics, COM, pos/vel sensors."""
    import mujoco_warp as mjwarp

    mjwarp.fwd_kinematics(m, d)
    mjwarp.sensor_pos(m, d)
    mjwarp.com_vel(m, d)
    mjwarp.sensor_vel(m, d)


def install() -> bool:
    """Patch mjlab's Simulation so forward() uses the light refresh. Idempotent."""
    global _installed
    if _installed or MODE == "full":
        return _installed
    if MODE != "light":
        raise ValueError(f"XT_SIM_FORWARD must be 'light' or 'full', got {MODE!r}")
    try:
        import warp as wp
        from mjlab.sim import sim as mjsim
    except ImportError:          # mjlab not installed (e.g. the CPU backtester env)
        return False
    Simulation = mjsim.Simulation
    original_create_graph = Simulation.create_graph

    def create_graph(self) -> None:
        original_create_graph(self)
        if self.use_cuda_graph:
            with mjsim._suspend_gc(), wp.ScopedDevice(self.wp_device):
                with wp.ScopedCapture() as capture:
                    light_forward(self.wp_model, self.wp_data)
                self.forward_graph = capture.graph

    def forward(self) -> None:
        with wp.ScopedDevice(self.wp_device):
            if self.use_cuda_graph and self.forward_graph is not None:
                wp.capture_launch(self.forward_graph)
            else:
                light_forward(self.wp_model, self.wp_data)

    Simulation.create_graph = create_graph
    Simulation.forward = forward
    _installed = True
    print("[xterra] sim.forward -> light refresh (kinematics + velocity); "
          "XT_SIM_FORWARD=full restores mjlab's full forward")
    return True
