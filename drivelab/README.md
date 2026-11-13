# DriveLab

A live testbench for any DHAV-1W deploy policy (360 in / 16 out, `deploy.yaml` next to the `.pt`).
It runs on the laptop and is driven from the laptop or from a phone on the same Wi-Fi.

**In this repo:** DriveLab also has a headless **backtester** (`backtest.py`: scripted 100 m sprint and push tests with a
measured HTML report) and a football-field world (w19). See [`document.md`](document.md) for how everything works,
what was added, and the assumptions and open questions.

**Realism options:** `backtest.py --profile realistic` adds 5 ms command latency, an IMU attitude filter and a gyro
bias to the organisers' loop. `--delay-ms`, `--overspeed coast|clamp`, `--target-clamp`, `--imu-tau`, `--gyro-bias`,
`--integrator` and `--impratio` set one option at a time. Without them the loop is unchanged.
[`realism.md`](realism.md) gives the mechanics, the reasons for each choice and the references.

## How it differs from the Stride dashboard

- **Physics is the organisers' evaluator.** The setup comes from the organisers' `build_context()`, imported from your repo's `scripts/sim2sim_mujoco_dhav1w.py`. That covers the deploy.yaml, the obs clips and scales, the history, the raw-action clip, the DC-motor torque–speed curve, spawn and payload. The per-step loop copies their `_rollout` line for line. Nothing is added: no motor noise and no command filter.
- **The browser draws everything (three.js).** The laptop sends about 5 KB of state per frame, never images, so its CPU stays on physics. The phone renders at its own frame rate.
- **Commands are applied as sent.**
  - The stick and key mapping is linear, with no deadzone, ramp or smoothing.
  - A command is written into the observation on the next 50 Hz policy step.
  - Releasing a stick sends 0.
  - The only safety rule is a deadman: if a non-zero command gets no update for 0.5 s (Wi-Fi drop), it becomes 0.

## Run

```bash
conda activate dhav          # from the repo root
python drivelab/make_worlds.py --check                     # once: builds drivelab/worlds/
python drivelab/drivelab.py --policy submission/final.pt
```

Then open the URLs it prints:

- **Laptop:** http://127.0.0.1:8770
- **Phone:** `http://<laptop-ip>:8770`. The phone must be on the same Wi-Fi. If the page doesn't load, run `sudo ufw allow 8770/tcp` (only if ufw is active).

Options:

| Option | Meaning | Default |
|---|---|---|
| `--worlds DIR [DIR ...]` | folders of world `.xml` files | `drivelab/worlds` |
| `--world NAME` | starting world | `flat (organisers)` |
| `--payload KG` | starting payload | |
| `--port N` | server port | `8770` |
| `--mesh-cell M` | mesh simplification for the browser; `0` = full detail | |
| `--repo DIR` | organisers' repo | the repo DriveLab sits in (`drivelab/..`) |

## Screen

| Area | What it shows |
|---|---|
| main view | chase / orbit / top / side camera |
| top-right inset | the robot alone, floating. Position and heading are removed; roll, pitch and every joint stay live. Arrows: orange = commanded velocity, blue = actual velocity, purple = body up. A level ring shows the horizon |
| graphs (right side; phone: Graphs tab) | vx / vy / wz against command (dashed), vz, roll / pitch against pose command, yaw, roll/pitch rates, height + tilt, top-view path with veer per 10 m, wheel contacts, and a joint table (q, dq, τ, and τ as a share of peak torque) |
| controls | see the table below |

Controls:

| Input | Effect |
|---|---|
| left stick | vx (up/down), vy (left/right) |
| right stick | wz |
| keyboard | W/S = vx, A/D = vy, Q/E = wz at full scale; Space = stop, R = reset, P = pause |
| gamepad | left stick and right X axis |
| Stick / key full-scale | sets the full-scale values. Defaults come from the policy's trained envelope; tick the box to go beyond it |
| Cruise | holds exact typed values until you press Stop |
| Pose | sliders within the trained ranges |
| Payload | respawns the robot with the new payload |
| Kicks | velocity impulse to the base, in the robot's heading frame |

## Events

After **every physics substep (0.5 ms)**, DriveLab checks for these events, so onset times are exact to 0.5 ms:

| Event | Fires when | Colour |
|---|---|---|
| **SELF-COLLISION** | two parts of the robot touch each other (MuJoCo already ignores neighbouring links, so anything flagged is real) | red |
| **TILT LEFT / TILT RIGHT** | roll moves more than ±18° away from the robot's own **standing** roll | amber |
| **PITCH NOSE-DOWN / NOSE-UP** | pitch moves more than ±18° away from its standing pitch | purple |

- **Standing reference:** DriveLab measures the robot's standing roll and pitch 0.5–1.0 s after every spawn; events are off until then. **re-home** makes the current attitude the reference, e.g. when you start on a slope.
- **Sign convention:** roll > 0 = right side down (TILT RIGHT); pitch > 0 = nose down.
- **Thresholds:** change them or switch each event type on or off in the Events box. They also exist as `--roll-thr`, `--pitch-thr` and `--no-pitch-events`.
- **Ending:** a tilt event ends once the robot has been back within 2° inside the threshold for 0.1 s; a self-collision ends after 0.1 s without contact. Each event records its peak deviation and duration.

When an event fires:
- **On screen:** a pulsing glow around the 3D view (red for self-collision, amber for tilt/pitch), an alert card with the event name, exact time, details, command and full state, a beep, the counter in the top bar, a coloured band on every graph, and the threshold lines on the roll/pitch graph.
- **In the terminal:** a line such as `[TILT RIGHT] #3 t=12.3455s roll +21.4° = +21.1° from standing +0.3° (limit ±18°) …`.
- **Saved to `logs/<session>/events/evNNN_<kind>_t<time>/`:** MuJoCo photos of the onset moment (chase plus two close-ups; for self-collisions the touching parts are drawn red), `browser_view.png` (what your browser showed), `event.json`, and `report.html` (photos, command, pose command, all base states, wheel contacts, event details, and per joint q, target, ω, τ, the motor's torque window and the policy action).
- **Summary:** `events.csv` has one row per event with its kind and label.
- **Pause option:** tick "pause on event" to freeze within one policy step (≤ 20 ms).

## Joint monitor

Open **joint monitor ↗** in the top bar, or `http://127.0.0.1:8770/joints`. It's a separate page, so you can put it on a second screen or a phone. It shows every joint at once, each with its own limits drawn on the graph:

| Section | Panels | Limit lines |
|---|---|---|
| **Positions q** | 12 leg joints (wheels are continuous) | measured q, PD target, standing pose, **physical hard stops** (MJCF joint range, red), **software soft limits** (training limit = hard range × 0.9 from `dhav1w_constants.py`, amber dashed). Shows the distance to the hard stop; the panel turns red within 0.02 rad of it |
| **Velocities ω** | all 16 | measured ω (plus the target for wheels), **physical**: motor no-load speed (red, where drive torque reaches 0), corner speed (red dotted, only braking beyond), wheel max free speed 40 rad/s (pink, `WHEEL_MAX_SPEED`); **software**: deploy.yaml wheel target clip ±45 (amber dashed) |
| **Torques τ** | all 16 | applied τ inside a shaded band showing the **torque window the DC motor can give at the joint's current speed**, the peak-torque lines, and red dots where τ sits on the window edge (saturated) |
| **Torque–speed diagrams** | one per motor type | the full motor envelope with the four legs' current operating points and their last 2 s trails |

**y-scale:** "fit limits" (default) keeps the limits in view; "fit data" zooms to the traces and shows arrows for off-screen limits.

**The motor model** is exactly the organisers' (`scripts/_actuator.py`, from `dc_actuator.py`, values from deploy.yaml):
- `τmax(ω) = min(τsat·(1 − ω/ωnl), τeffort)` and `τmin(ω) = max(τsat·(−1 − ω/ωnl), −τeffort)`, with ω clamped to ±ωcorner = ±ωnl·(1 + τeffort/τsat).
- Full torque is available only at standstill; at the no-load speed the motor can no longer drive, only brake.
- The organisers' README says the endpoints are real and the straight line between them is an approximation. The wheel's 45 rad/s no-load speed is a placeholder; its real top speed is 40 rad/s (3.44 m/s rolling).

## World library (w05–w19)

Build them once (rebuild any time; everything is seeded, so the same worlds come out). They're written into `drivelab/worlds/`. (w01–w04 were not in the bundle this copy came from.)

```bash
python drivelab/make_worlds.py --check          # all of them, plus a compile check
python drivelab/make_worlds.py --only w16 w18   # just some
```

| World | What it is |
|---|---|
| w05_beach | dry / wet / soft sand with dunes and ripples (soft-ground physics) |
| w06_puddles | 10 puddles, 5–24 cm deep (water physics) |
| w07_banked_uturn | 12 % garage ramp up 2.4 m, 180° U-turn (radius 6 m) banked 15°, ramp back down, walls |
| w08_cobblestone | rounded stones 3–6 cm proud, mortar gaps, missing and sunken stones (2 cm grid) |
| w09_forest_trail | dirt trail with a 5° side slope, roots, half-buried rocks, a loose 8 kg branch, trees |
| w10_gravel_road | loose gravel over a hard base, crowned road, two packed wheel ruts 5 cm deep (soft-ground physics) |
| w11_grass_holes | soft springy grass, gentle bumps, 14 **hidden** holes 10–15 cm deep (the grass you see covers them) |
| w12_mud_farm_track | tractor ruts and centre ridge, firm and deep sticky mud alternating, water in the ruts (soft-ground + water) |
| w13_warehouse | slick epoxy floor (μ 0.40) with expansion joints, racks and a 1.8 m aisle, loose 25 kg pallets, dock ramp with a lip |
| w14_black_ice | asphalt with 12 ice patches (μ 0.08) you can barely see, including split-μ patches under one side only |
| w15_snow | 10 cm fresh snow on frozen ground, packed old tracks, two drifts (soft-ground physics) |
| w16_stream_crossing | 8 m stream, 10–20 cm deep, slippery cobble bed, **current** about 1 m/s pushing sideways (water + flow physics) |
| w17_surface_gauntlet | asphalt → wet tile → sand → grass → ice → … every 5 m, two laps |
| w18_knockables | ~70 loose objects, all ≤ 10 cm tall, with real masses; slalom, a brick gate and a sandbag gate (1 m gaps) |
| w19_football_field | 125 m grass field for the 100 m dash: gentle undulation, 10 bumps and 10 potholes (5–10 cm, smooth) near the line, 10 m marks. Added in this repo; its numbers are assumptions, see `document.md` |

### Soft-ground and water physics

MuJoCo can't simulate sand grains, snow, mud or water, so DriveLab adds them as forces on every 0.5 ms physics step (`media.py`):

- **Sand, gravel, snow, mud** use textbook wheel-on-soil models (Bekker–Wong). Each wheel sinks until the soil carries its load, and the soil pushes back against the rolling wheel. Grip depends on slip, and sideways grip comes from the same soil strength. Mud is also sticky (extra drag that grows with sinkage).

  | Soil | Sinkage per wheel at standstill |
  |---|---|
  | dry sand | ~2.4 cm |
  | wet sand | ~0.6 cm |
  | soft sand | ~4 cm |
  | loose gravel | ~1.4 cm |
  | deep mud | ~4.6 cm |
  | fresh snow | down to the frozen ground |

  If a leg or the body digs in, it gets pushed back and dragged, and the HUD flags it as **body part(s) in the ground**.
- **Water:** buoyancy and drag on every part below the water line. Drag uses each part's real projected area (boxes, cylinders and so on, exact for the orientation it moves in) and its speed **relative to the water**, plus churning drag on spinning wheels.
- **Stream current:** speed along the stream scales with local depth (deeper water flows faster, a standard river-flow rule called Manning's law). It's faster near the surface and slower near the bed, following the standard 1/7 power law. It also pulses (±12 % over 7.3 s, ±6 % over 2.1 s). The HUD shows the current at the robot and how hard it's pushing.
- **Loose objects** (w09, w13, w18) are normal MuJoCo bodies with real masses and frictions. The HUD counts how many have been knocked more than 5 cm, how many are moving, and how far the furthest went.

**Limits:** these are models, not grains or fluid. There's no slip-sinkage, no splash or bow wave, and no ruts left behind. Worlds marked "physics" above only work in DriveLab: in the organisers' or Stride driver the soft ground is only a picture (the robot drops to the hard layer under it) and water does nothing.

## Output

- Every session (each start, reset or world switch) writes `logs/<time>_<world>/telemetry.csv` (now also with each joint's target and torque window): 50 Hz, command, pose, position, body velocity, rates, rpy, tilt, fall, contacts, and q/dq/τ/action for all 16 joints.
- Fall means tilt ≥ 70°, the challenge limit. The banner tells you to press Reset.
