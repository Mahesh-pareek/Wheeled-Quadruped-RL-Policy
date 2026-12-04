# it3 — mirror symmetry + yaw at speed

it1 plus rsl_rl's mirror loss (Mittal et al., ICRA 2024) and wider yaw coverage.

- `symmetry.py`: sagittal mirror of the term-major 360-d actor obs and the 16-d action. FL↔FR and RL↔RR swap; hip abduction (x-axis) flips sign; thigh/calf/wheel (y-axis) keep sign; vy, ωx, ωz, g_y and roll command flip. Verified to be an exact involution. baseline_v2 starts at ‖π(Mx) − Mπ(x)‖ ≈ 0.46 (mean ‖a‖ 0.88).
- Mirror loss only, coefficient 0.5 (`XT_MIRROR_COEF`). The 414-d critic is not mirrored.
- Yaw command ±1.5 rad/s, `track_ang_vel_z` weight 1.5 and std_max 0.5.

Task `xTerra-Mjlab-Velocity-SymmetryYaw-Dhav1w-Phase1`.
