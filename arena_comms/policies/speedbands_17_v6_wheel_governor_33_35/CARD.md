# v6_gov_sprint45: PR 52 head tree (a258687 settings: both load detectors) with the wheel cap done by the deploy governor
Clamp(wheel_gov_lo 33, wheel_gov_hi 35): drive torque fades from |dq| 33 to 35 on the predicted wheel speed, braking untouched.
Slow branch clip: SlowOrFast(slow_wheel_max 34). Sprint from 4.5 m/s: speed_bands hi_up 4.5 / hi_dn 4.25, FastMixer terrain_low 4.25 /
terrain_high 4.5. TiltFix (7-7.5) and HeadHold (to 7.25) left as shipped. Shipped nets (no retrain).
