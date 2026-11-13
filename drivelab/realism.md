# DriveLab realism options

DriveLab steps every policy through the organisers' own loop (`Sim.step`, copied line for line). That loop makes several idealisations on purpose:
- it gives the policy the simulator's exact IMU state;
- it applies a position target the instant the policy emits it;
- it lets a motor above its no-load speed brake but not drive.

The team has no robot, so the simulator is our only evidence. A policy that is fast only under those idealisations is a risk on hardware, and possibly in the hidden sim evaluation.

`drivelab/realism.py` makes each idealisation explicit and switchable. `backtest.py --profile realistic` runs the set we consider realistic, and each option can also be set on its own. **With no option given, DriveLab runs the organisers' loop unchanged**: `Sim.step` takes the original code path whenever `realism` is `None`, which is the case for the live server and for `--profile ideal`.

```
python drivelab/backtest.py sprint --world flat --profile realistic
python drivelab/backtest.py sprint --world flat --delay-ms 10 --label delay10
python drivelab/backtest.py sprint --world w19 --overspeed coast --label coast
```

## 1. Old vs new, mechanism by mechanism

### Actuators

| Mechanism | Organisers' loop (`--profile ideal`) | Option | What a real motor driver does |
|---|---|---|---|
| PD law | `tau = kp(q* - q) - kd*dq`, every 0.5 ms physics substep | unchanged | MIT-style drivers compute this on the motor MCU at the PWM rate (kHz) [4]. The 0.5 ms substep is a fair stand-in |
| Torque saturation | DC-motor band from `deploy.yaml`: stall torque at rest, falling linearly to 0 at no-load speed; instant clip, no windup | unchanged | Per-cycle current clamp (`I_MAX`) with no integrator in the PD path. The voltage limit caps current at speed, which gives the same droop [4, 5] |
| Above no-load speed | `brake`: no driving torque, braking up to the effort limit | `--overspeed coast` (zero torque) or `clamp` (full braking) | Back-EMF exceeds the bus voltage, so current regenerates and brakes; `brake` matches that. The driver disables its gates (`coast`) only on a bus-overvoltage fault [4]. `coast` is therefore a fault case, not the norm |
| Target outside the joint range | Passed to the PD, which then saturates (a bang-bang torque request) | `--target-clamp` | The reference firmware clamps only to its CAN packet range (±12.5 rad), not to joint limits [4]. xTerra's host stack is unknown, so this is a bracket |

### Timing and solver

| Mechanism | Organisers' loop | Option | Why |
|---|---|---|---|
| Command latency | none | `--delay-ms`: targets reach the PD that many ms late, on all 16 joints | The organisers' template trains legs with a random 1–4 physics-step lag (`DHAV1W_*_DELAYED_CFG`; mjlab calls it "communication and bus latency"). Spot buffers actions by 5 ms [3]. For a fixed delay, delaying actions equals delaying observations plus actions in total [3], so this one option also covers sensor latency |
| Integrator, impratio | from `dhav1w.xml`: RK4, impratio 100, 0.5 ms | `--integrator`, `--impratio` | Training (mjlab) uses `implicitfast`. A changed integrator should not change a converged result |

### Sensors

| Mechanism | Organisers' loop | Option | Why |
|---|---|---|---|
| Projected gravity | exact, from the true orientation | `--imu-tau`: complementary attitude filter | A real IMU estimates "down" from an accelerometer that also feels launch, braking and stance impacts. Gyro integration propagates the estimate, and the accelerometer's specific force (finite-differenced base velocity minus gravity) pulls it back with time constant τ. Runs every substep. Self-check: `python drivelab/realism.py` |
| Gyro bias | none | `--gyro-bias X Y Z` [rad/s] | A constant yaw-rate bias becomes a steady steering offset in a leaky heading integrator. Roll and pitch bias are corrected by gravity |

## 2. The realistic profile

`--profile realistic` = 5 ms command latency + IMU filter τ = 1 s + 0.01 rad/s yaw-gyro bias, with the organisers' `brake` law, no target clamp and their 0.5 ms RK4 physics.

| Choice | Why it is not idealised | Why it is not pessimistic |
|---|---|---|
| 5 ms latency | A bus and Raspberry-Pi inference are never zero | The low end of the template's 5–20 ms training lag; matches Spot [3] |
| IMU τ = 1 s | Acceleration leaks into "down" | A typical AHRS gain. τ = 0.3 s is the stress case |
| 0.01 rad/s yaw bias | The residual after start-up gyro calibration | An uncalibrated MEMS gyro (0.03) is the stress case |
| `brake` above no-load | — | What FOC voltage saturation physically does; `coast` needs a driver fault |
| no target clamp | — | The reference MIT-style firmware does not clamp to joint limits |
| 0.5 ms RK4 | — | Converged. We checked that the 8.5 m/s sprint keeps its speed at 1 ms and 2.5 ms, both in mjlab itself (8.16 vs 8.22 m/s) and in a CPU backtester |

## 3. Not modelled, and why

- **Encoder quantisation and differenced velocity:** negligible. A 14-bit encoder behind the 10:1 gear gives about 4e-5 rad at the joint.
- **Backlash, dropped CAN frames, vibration-correlated IMU noise:** real, but we have no data on their size, and a guessed amplitude would make the profile pessimistic. They are untested.
- **Battery sag, weaker motors, low grip:** these are robustness brackets rather than sensor or timing idealisations. The organisers' `--actuator-scale`, `--friction-scale` and DriveLab's worlds already cover them.
- **Thermal derating:** a single 100 m dash is shorter than winding thermal time constants.

## 4. References

1. Hwangbo et al., "Learning agile and dynamic motor skills for legged robots", Science Robotics 2019, [arXiv:1901.08652](https://arxiv.org/abs/1901.08652). Actuator network learned on hardware.
2. Margolis et al., "Rapid Locomotion via Reinforcement Learning", RSS 2022, [arXiv:2205.02824](https://arxiv.org/abs/2205.02824).
   - Mini Cheetah, 3.9 m/s.
   - PD kp 20 / kd 0.5 behind a 50 Hz policy; motor strength randomised 90–110%.
   - Names actuator limits as a high-speed issue.
3. Miller et al., "High-Performance Reinforcement Learning on Spot: Optimizing Simulation Parameters with Distributional Measures", 2025, [arXiv:2504.17857](https://arxiv.org/abs/2504.17857).
   - Fitted torque-speed limits and joint friction; control law at 200 Hz in sim; 5 ms action buffer.
   - 5.2 m/s flying trot.
   - The real motors "struggle to produce negative torque during swing leg recirculation", attributed to unmodelled power limits.
4. Katz, "A Low Cost Modular Actuator for Dynamic Robots", MIT MS thesis 2018, [dspace 1721.1/118671](https://dspace.mit.edu/handle/1721.1/118671), and firmware [bgkatz/motorcontrol](https://github.com/bgkatz/motorcontrol).
   - PD in the current-loop ISR; `I_MAX` clamp without windup; voltage-saturation limit.
   - Field weakening off by default; `p_des` clamped only to the packet range.
   - An overvoltage fault disables gate drive.
5. Isaac Lab actuator documentation, [DC motor model](https://isaac-sim.github.io/IsaacLab/main/source/concepts/actuators.html). Four-quadrant torque-speed clipping; a physical actuator limits speed through its torque curve, not a velocity clamp.
6. mjlab `DcMotorActuatorCfg.delay_min_lag` / `delay_max_lag`: command delay in physics steps, described as "communication and bus latency". Used by the organisers' template as `DHAV1W_*_DELAYED_CFG` with lag 1–4.
