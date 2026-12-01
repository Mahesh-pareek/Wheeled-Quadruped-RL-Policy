# 01 — What runs on the robot interface

`controller.py` adds six sprint parameters: one stiffness adjustment and one damping adjustment for each of hip, thigh and knee. The values are shared across all four legs. Joint position error and joint velocity turn these values into small target-position corrections, capped at 0.03 rad.

`observation.py` permits the correction only during straight, neutral-pose sprinting, with no active disturbance/recovery guard. It uses the same public 360-value observation history as the parent. Wheel targets receive no direct correction. The inherited motor limiter still runs inside the parent; the new outer correction can increase requests again, which is measured and disclosed rather than treated as a hard torque guarantee.

`tree.py` and `blocks.py` assemble the inherited PR44 routing, sensors and frozen networks in `nets/`. `reactive.py` adds the earlier brief standing push assist after 1.5 seconds of quiet rest. Its effect is distinct from sprint impedance. Low-speed rolling stays on the original path.

No PPO actors or confidence networks were retrained in this experiment. No learned critic runs at inference.

## MISC

For physical PD gains Kp=40 and Kd=1, the extra target is `(0.1*theta_p*joint_error - 0.3*theta_d*joint_velocity/40)`, clipped to ±0.03 rad, converted to action units and multiplied by sprint permission. Descriptor bounds can shorten the correction towards zero. Delay, torque-speed law and true actuator clipping remain in the simulator. The published braking curve and electrical/thermal parameters are still incomplete.
