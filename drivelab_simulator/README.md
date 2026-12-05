# DriveLab

A live MuJoCo test bench for any DHAV-1W deploy policy (360 in / 16 out, with its `deploy.yaml` next to the `.pt`).
You drive the robot with keys, sticks or a phone, and DriveLab records and explains what the policy does:
tilts, self-collisions, joint and motor limits, wheel contact, a scripted 100 m dash.

It runs on your laptop. You open it in a browser on the laptop or on a phone on the same Wi-Fi.

**Leg motor limit.** By default the 12 leg joints use the 21 Nov bench torque–speed curve instead of the evaluator's linear law; run with `--motor sim` to get exactly what the scorer runs. See [the motor model](#motor-model).

**What you can do with it**

| I want to... | Use |
|---|---|
| drive a policy and see how it behaves | the sticks, keys or gamepad ([Screen](#screen)) |
| catch tilts, self-collisions and wheel overspeed | [Events](#events) |
| push the robot as in the problem statement (250 N for 0.1 s), at a chosen point and direction | Push, in [Screen](#screen) |
| see which joints hit a limit, and how hard the motors work | [Joint monitor](#joint-monitor) and [Joint-limit log](#joint-limit-log) |
| keep a short recording of something that just happened | [Clips](#clips-short-recordings) |
| measure a standard 100 m sprint and stop | [100 m dash](#100-m-dash) |
| test on sand, mud, water, ice, a stream, loose objects | [World library](#world-library-w05w18) |
| test with a load on the robot | [Payloads](#payloads) |
| run short evaluations on a policy, one by one or all together, and get a report | [Evaluation](#evaluation) |

## Quick start

DriveLab lives in the repo it tests against, so with a normal checkout you need no paths.

**1. Install** (Python 3.10+; any environment that already runs the repo's `sim2sim` script works):

```bash
pip install -r drivelab_simulator/teammate/requirements.txt     # mujoco, numpy, pyyaml, torch
```

**2. Run** from the repo root:

```bash
python drivelab_simulator/drivelab.py                              # drives submission/final.pt
python drivelab_simulator/drivelab.py --policy path/to/final.pt    # any other policy
```

**3. Open the URL it prints.**

- **Laptop:** http://127.0.0.1:8770
- **Phone:** `http://<laptop-ip>:8770`, on the same Wi-Fi. If the page doesn't load, allow the port: `sudo ufw allow 8770/tcp` (only if ufw is active).

The first start downloads three.js once into `~/.cache/drivelab`. Stop with Ctrl+C.

**4. First five minutes**

1. Hold **W** to drive forward (**S** back, **A/D** sideways, **Q/E** turn, **Space** stop, **R** reset).
2. Watch the status bar at the top. Orange means close to a limit, red means past it. Click an item to open its tab.
3. Open **Joint monitor** (top bar) to see every joint against its limits.
4. Press **C** after something interesting to save the last 10 s and the next 5 s as a clip.
5. Press **M** for the 100 m dash.

Everything is written to `drivelab_simulator/logs/<session>/` ([Output](#output)).

**5. Optional: more worlds.** The built-in world is the organisers' flat ground. Generate the 14 extra worlds once, then restart DriveLab and pick them from the dropdown ([World library](#world-library-w05w18)):

```bash
python drivelab_simulator/make_worlds.py          # writes drivelab_simulator/worlds/
```

### Options

| Option | Meaning | Default |
|---|---|---|
| `--policy FILE` | policy to drive | `<repo>/submission/final.pt` |
| `--repo DIR` | the organisers' repo whose `scripts/sim2sim_mujoco_dhav1w.py` defines the physics | the repo this folder sits in |
| `--worlds DIR [DIR ...]` | folders of world `.xml` files | `drivelab_simulator/worlds` |
| `--world NAME` | starting world | `flat (organisers)` |
| `--payload KG` | starting payload (more under [Payloads](#payloads)) | none |
| `--port N` | server port | `8770` |
| `--roll-thr DEG`, `--pitch-thr DEG`, `--no-pitch-events` | tilt event settings ([Events](#events)) | 17, 17, pitch events on |
| `--wheel-cap RAD_S` | wheel overspeed event limit ([Events](#events)) | 33 |
| `--mesh-cell M` | mesh simplification for the browser; `0` = full detail | `0.004` |

### Troubleshooting

| Symptom | Fix |
|---|---|
| `invalid value for environment variable MUJOCO_GL` | set `MUJOCO_GL` yourself: `glfw` on macOS (DriveLab now picks it by default), `egl` on a headless Linux machine |
| `no worlds found` | `--repo` doesn't point at the organisers' repo (it must contain `xterra_loco/`) |
| phone can't connect | same Wi-Fi as the laptop, and the port is open (see step 3) |
| event photos missing | no OpenGL context for MuJoCo (see `MUJOCO_GL` above); browser snapshots are still saved |

## How it relates to the organisers' evaluator

- **The physics is the organisers' evaluator.** The setup comes from the organisers' `build_context()` in the repo's `scripts/sim2sim_mujoco_dhav1w.py`: deploy.yaml, obs clips and scales, history, raw-action clip, DC-motor torque-speed curve, spawn and payload. The per-step loop copies their `_rollout` line for line. Nothing is added: no motor noise and no command filter.
- **The browser draws everything (three.js).** The laptop sends about 5 KB of state per frame, never images, so its CPU stays on physics.
- **Commands are applied as sent.** The stick and key mapping is linear, with no deadzone, ramp or smoothing. A command is written into the observation on the next 50 Hz policy step, and releasing a stick sends 0. The only safety rule is a deadman: a non-zero command that gets no update for 0.5 s (Wi-Fi drop) becomes 0.

## Screen

| Area | What it shows |
|---|---|
| main view | chase / orbit / top / side camera |
| top-right inset | the robot alone, floating. Position and heading are removed; roll, pitch and every joint stay live. Arrows: orange = commanded velocity, blue = actual velocity, purple = body up. A level ring shows the horizon |
| status bar (header) | live speed · tilt (worst of roll / pitch against its event limit) · COM margin to the support polygon · joints outside their standing limits · closest self-gap · worst joint torque request (wanted ÷ available). Orange = close to a limit, red = past it. Click an item to open its tab. The **Events** counter opens the Events tab |
| graphs (right side; phone: Graphs tab) | seven tabs; the graph tabs share one time window (under the tab bar); the browser remembers the last tab:<br>**Overview**: vx, wz and roll/pitch against command, wheel contacts<br>**Motion**: vx, vy, wz, vz; roll/pitch, yaw, roll/pitch rates, height + tilt; path<br>**Legs**: floor projection with standing limits; the four leg side views<br>**Contacts**: self-collision clearance; soft ground / water and payload motion (when present)<br>**Motors**: torque graph with its filters; joint table; link to the joint monitor<br>**Events**: event settings and the event list. The tab turns red when a new event happens while another tab is open<br>**Capture**: clips and recording, gait clips, 100 m dash |
| controls | tabs on a laptop: **Drive** (command limits, constant command) · **Pose** · **Payload** · **Disturbance and session**; the phone's Setup tab shows them all. See the table below |

Controls:

| Input | Effect |
|---|---|
| left stick | vx (up/down), vy (left/right) |
| right stick | wz |
| keyboard | W/S = vx, A/D = vy, Q/E = wz at full scale; Space = stop, R = reset, P = pause |
| gamepad | left stick and right X axis |
| Command limits | sets the full-scale values. All four (vx+, vx−, vy, wz) default to 10, and "Allow commands outside the trained envelope" is ticked by default. Untick it to clamp the stick and constant commands to the trained envelope from deploy.yaml (hover the box to see it) |
| Constant command | holds exact typed values until you press Stop |
| Pose | sliders within the trained ranges |
| Payload | respawns the robot with the new payload |
| Push (Disturbance tab) | a **force** on the body, as in the problem statement: lateral push of **250 N for 0.1 s** (the defaults; **PS values** sets them back). Choose the side hit (left, right, front, back), the place along it and the height (bottom, centre, top, payload): the same 48 points and the same method as the protocol's push cases (`evaluation/cases.py` `placements()`, applied as in `evaluation/run.py`). **Turn arrow** (±80°, seen from above) and **Tilt arrow** (±80°, + pushes down) change the direction; 0 / 0 (**Straight in**) is the protocol's horizontal push into the side. The direction is fixed at the robot's heading when the push starts. A yellow arrow shows the aim before you press **Push**; a red arrow and dot show the push while it acts (kept 1.5 s, dimmed). The panel gives the impulse (N·s) and the horizontal and vertical parts of the force. Each push is printed as a `[PUSH]` line in the terminal |
| Velocity kick | the older control: adds a velocity (m/s) to the base directly, in the robot's heading frame; not a force |

## Events

After **every physics substep (0.5 ms)**, DriveLab checks for these events, so onset times are exact to 0.5 ms:

| Event | Fires when | Colour |
|---|---|---|
| **SELF-COLLISION** | two parts of the robot touch each other (MuJoCo already ignores neighbouring links, so anything flagged is real) | red |
| **TILT LEFT / TILT RIGHT** | roll moves more than ±17° away from the robot's own **standing** roll | amber |
| **PITCH NOSE-DOWN / NOSE-UP** | pitch moves more than ±17° away from its standing pitch. **On by default** | purple |
| **WHEEL OVERSPEED** | any wheel turns faster than **33 rad/s** (organiser rule: wheels at or below 33-35 rad/s; `--wheel-cap`). One event per stretch over the limit, closed after 1 s below it; per wheel the peak, the time over the limit and whether the wheel was on the ground | blue |

- **Standing reference:** DriveLab measures the robot's standing roll and pitch 0.5–1.0 s after every spawn; events are off until then. **Set standing reference** (Events tab) makes the current attitude the reference, e.g. when you start on a slope.
- **Sign convention:** roll > 0 = right side down (TILT RIGHT); pitch > 0 = nose down.
- **Thresholds:** change them or switch each event type on or off in the Events box. They also exist as `--roll-thr` and `--pitch-thr` (default 17 each) and `--no-pitch-events` (pitch events are on unless you pass it).
- **Ending:** a tilt event ends once the robot has been back within 2° inside the threshold for 0.1 s; a self-collision ends after 0.1 s without contact. Each event records its peak deviation and duration.

When an event fires:
- **On screen:** a pulsing glow around the 3D view (red for self-collision, amber for tilt/pitch), an alert card with the event name, exact time, details, command and full state, a beep, the counter in the top bar, a coloured band on every graph, and the threshold lines on the roll/pitch graph.
- **In the terminal:** a line such as `[TILT RIGHT] #3 t=12.3455s roll +18.4° = +18.1° from standing +0.3° (limit ±17°) …`.
- **Saved to `logs/<session>/events/evNNN_<kind>_t<time>/`:** MuJoCo photos of the onset moment (chase plus two close-ups; for self-collisions the touching parts are drawn red), `browser_view.png` (what your browser showed), `event.json`, and `report.html` (photos, command, pose command, all base states, wheel contacts, event details, and per joint q, target, ω, τ, the motor's torque window and the policy action).
- **Summary:** `events.csv` has one row per event with its kind and label.
- **Pause option:** tick "pause on event" to freeze within one policy step (≤ 20 ms).

## Joint monitor

Open **Joint monitor** in the top bar, or `http://127.0.0.1:8770/joints`. It's a separate page, so you can put it on a second screen or a phone. It shows every joint at once, each with its own limits drawn on the graph:

| Section | Panels | Limit lines |
|---|---|---|
| **Time at maximum torque** (top of the page) | all 16, one bar each | the share of the current run (since the last reset, world or payload change; paused time not counted) that the actuator holds the most torque it can give, counted on every 0.5 ms physics substep. Blue: applied torque within 1 % of peak (hip/thigh 38.71, calf 77.42, wheel 14 N·m; with `--motor sim` 40, 80, 14). Orange: below peak, but the request was clipped by more than 1 % of peak because of the motor's speed-dependent window; this includes moments when no torque is left in the requested direction. The big number is both together; the full bar is the whole run |
| **Positions q** | 12 leg joints (wheels are continuous) | measured q, PD target, standing pose, **physical hard stops** (MJCF joint range, red), **software soft limits** (training limit = hard range × 0.9 from `dhav1w_constants.py`, amber dashed). Shows the distance to the hard stop; the panel turns red within 0.02 rad of it |
| **Velocities ω** | all 16 | measured ω (plus the target for wheels), **physical**: motor no-load speed (red, where drive torque reaches 0), corner speed (red dotted; bench curve: driving torque starts to fall, simulator law: only braking beyond), wheel max free speed 40 rad/s (pink, `WHEEL_MAX_SPEED`); **software**: deploy.yaml wheel target clip ±45 (amber dashed) |
| **Torques τ** | all 16 | **applied τ** (solid, what the motor gave) and **wanted τ** (red dashed, what the PD controller asked for), inside a shaded band showing the **torque window the motor had when that torque was clipped**, plus the peak-torque lines. Red dots mark saturation: wanted was clipped by more than 1 % of peak. The header shows applied / wanted; "asked" is wanted ÷ the torque available in that direction, so above 100 % means more than the motor has, and ∞ means none was left that way (beyond the no-load speed) |
| **Torque–speed diagrams** | one per motor type | the full motor envelope with the four legs' current operating points and their last 2 s trails |

**y-scale:** "fit limits" (default) keeps the limits in view; "fit data" zooms to the traces and shows arrows for off-screen limits.

### Motor model

**Leg joints, default (`--motor bench`, `motor.py`):** the 21 Nov bench fit to a torque-sensor sweep of the leg actuator, joint side.

| | hip, thigh | calf (2:1 linkage) |
|---|---|---|
| driving torque limit | `min(38.71, 53.34 − 0.9759ω − 0.04997ω²)` | twice the torque at half the speed |
| flat up to (corner speed) | 9.94 rad/s | 4.97 rad/s |
| no driving torque from | 24.3 rad/s | 12.15 rad/s |
| braking limit (**assumed**, not measured) | the driving curve mirrored (team rule, 4 Dec): nothing above 24.3 rad/s | the same, nothing above 12.15 rad/s |

Driving at negative speed is the mirror image (also assumed). Until 4 Dec braking was flat at the plateau (38.71 N·m, calf 77.42 N·m) at every speed. Compared with the simulator law, the bench curve gives a little less torque at standstill and much more at speed. The wheels are not covered by the fit.

**Wheels always, and every joint with `--motor sim`:** exactly the organisers' law (`scripts/_actuator.py`, from `dc_actuator.py`, values from deploy.yaml):
- `τmax(ω) = min(τsat·(1 − ω/ωnl), τeffort)` and `τmin(ω) = max(τsat·(−1 − ω/ωnl), −τeffort)`, with ω clamped to ±ωcorner = ±ωnl·(1 + τeffort/τsat).
- Under this law, full torque is available only at standstill; at the no-load speed the motor can no longer drive, only brake.
- The organisers' README says the endpoints are real and the straight line between them is an approximation. The wheel's 45 rad/s no-load speed is a placeholder; its real top speed is 40 rad/s (3.44 m/s rolling).

Every value DriveLab shows or logs for a step comes from the same instant, the end of that 20 ms policy step (details in the table below). Applied torque is always inside the motor's window, because the motor law clips it. Only the request can exceed it. The window and the torque–speed dots use the joint speed of the substep where the clip happened, not the speed at the end of the policy step, because near the no-load speed the window moves fast. `telemetry.csv` holds `tau_wanted_*` and `dq_at_clip_*`, and its `tau_min_*` / `tau_max_*` are that same clip-time window.

### When each value is taken

Each 20 ms policy step runs 40 physics substeps of 0.5 ms. Every value DriveLab shows or logs for a step refers to the end of that step, time `t`:

| Values | From |
|---|---|
| joint angles `q`, joint speeds `dq` | the state at `t` |
| applied torque `tau`, its window `tau_min`/`tau_max`, `tau_wanted`, `dq_at_clip` | the last substep (`t` − 0.5 ms … `t`), the moment the motor clip ran |
| attitude (roll/pitch/yaw, tilt), base velocity, position, contacts, 3D view, clearance | MuJoCo's kinematics of the last substep (`t` − 0.5 ms), the same values the organisers' loop reads for the policy's observation |
| command, PD target, action | held constant for the whole step |

So the largest offset between any two values in a frame is 0.5 ms. `python drivelab_simulator/tools/check_timing.py` checks a session: every (speed, applied torque) point must lie inside the motor envelope.

## Clips (short recordings)

Two buttons in the top bar; settings and the list of saved clips are in the **Capture** tab.

- **Save clip (key C):** saves the last **10 s** before the press and the next **5 s** after it. Both numbers are set in the tab and remembered by the browser. A rolling 40 s buffer is always kept, so the "before" part is already there. The button counts down while the "after" part is simulated. Writing the files happens in the background, so the simulation doesn't pause.
- **Record (key V):** records from start until you press it again (the button then reads Stop), streaming to disk.
- **Label and note:** the text boxes in the tab go with the next clip or recording, e.g. "brake 7 m/s, PR17 latest".
- **Reset, world or payload change, or stopping DriveLab** saves anything pending with what exists. A clip cut short is marked `truncated`.
- **Paused time isn't recorded.**

Each clip is a folder `logs/<session>/clips/clipNNN_<label>_t<start>/`:

| File | Content |
|---|---|
| `telemetry.csv` | the session's 50 Hz columns (same header as the session's `telemetry.csv`), only for the span |
| `substeps.csv.gz` | every 0.5 ms physics substep (2 kHz): `t`, then `q_*`, `dq_*`, `tau_*` (applied) and `tau_wanted_*` for all 16 joints. Off if you untick "2 kHz motor data" (that tick box applies to recordings started afterwards) |
| `clip.json` | label, note, span, world, payload, policy; a summary (max and mean speed, roll and pitch range, closest self-gap, % of time each wheel was off the ground, % of time each joint's torque request was clipped); every event and every joint-limit episode that overlaps the span |

`substeps.csv.gz` is large: up to about 5 MB per 15 s clip and about 20 MB per minute of REC.

**Viewing a clip later** (from its 50 Hz telemetry, no re-simulation):
- `python drivelab_simulator/tools/clip_page.py <clip folder>` writes `clip_view.html`: model, build hash, world and time, the clip summary, its events and plots.
- `MUJOCO_GL=egl python drivelab_simulator/tools/clip_video.py <clip folder>` writes `clip_video.mp4` and `clip_video_side.mp4` (50 fps, following camera, text overlay), posing the robot frame by frame from the logged base pose and joint angles on the organisers' flat scene.

## Wheel contact

How long each wheel is on the ground, and in which direction from its axle it touches.

- **Live:** the **Contacts** tab shows each wheel's share of the time window spent in contact, whether it is on the ground now, and its current contact angles. The wheel boxes in the Overview tab show the same shares.
- **Contact map (key T):** saves the last **10 s** (length set in the Capture tab, 1-30 s) to `logs/<session>/contact/contactNNN_t<time>/`: `contact.png` and `contact.json`.
- **100 m dash:** every dash also writes `dash_contact.png`, puts the contact data of every step in `dash.json` (`steps[].contacts.wheel_contact`) and adds `wheel_contact_pct` to its summary.
- **telemetry.csv** (and so every clip and recording) has `contact_<wheel>_{fore,side,fore_grav,side_grav}_deg` and `contact_<wheel>_{x,y,z}_cm`, empty while the wheel is airborne.

Definitions:

| Item | Meaning |
|---|---|
| in contact | the wheel's collision cylinder touches something that is not the robot; sampled at 50 Hz |
| contact point | mean of the wheel's contact points, weighted by normal force |
| angle | of the vector from the axle (cylinder centre) to the contact point, from straight down. fore > 0: in front of the axle; side > 0: to the left |
| body frame | down is the body's -z (used in the images); changes with body pitch, roll, wheel lean and terrain |
| gravity frame (`_grav`) | down is world -z, yaw removed; terrain slope and wheel lean only |

**Reading `contact.png`:** a bar chart of contact time per wheel and block, then one block for the whole window (or run) and one per 1 m/s band of forward speed. Each wheel has a **direction density map** (looking down on the contact patch: up = in front of the axle, left = left; dashed lines = the rim edges, about 17 deg) and a **histogram** of the fore/aft angle. On flat ground the body-frame angles mostly show body pitch, roll and wheel lean; the `_grav` fore angle is close to 0 there.

## 100 m dash

**100 m dash** in the top bar (key **M**) runs a scripted straight sprint and stop with the world, payload and policy that are loaded now. The ramp rate is set in the **Capture** tab (default 2 m/s², remembered by the browser).

1. **Settle:** command 0 until the robot has been at rest (|v| < 0.05 m/s) for 1 s, at most 15 s. Then the start position and heading are taken. Distance means distance along that heading.
2. **Accelerate:** the forward command ramps from 0 to the current **forward vx command limit** at the ramp rate, then holds. vy and yaw rate stay 0. Manual inputs (keys, sticks, gamepad, constant command) are ignored during the dash.
3. **Brake:** at 100 m the command goes to 0. Recording goes on until the robot has been at rest for 1 s, or 20 s have passed.
4. **Outcome:** `completed`; `aborted` (the button again, Esc, reset or world/payload change, or 100 m not reached in 120 s); or `fell` (tilt ≥ 70°).

A small status pill (phase, distance, speed) shows in the top bar. During the run only states are recorded. The images and the video are rendered afterwards in a background thread from a copy of the model, so the simulation doesn't slow down.

Each dash is a folder `logs/<session>/dash/dashNNN_<YYYYMMDD_HHMMSS>/`:

| File | Content |
|---|---|
| `dash.json` | every 50 Hz step: phase, commands, base position/quaternion/velocity/rpy/angular velocity, CoM, payload CoM, q/dq/τ/τ wanted/dq at clip for all 16 joints, actions, contacts, world positions of the traced points, full qpos; the events and joint-limit episodes during the dash; a `summary` (time to 100 m, top speed and when, braking distance and time, max \|roll\| and \|pitch\|, which side it tipped to while braking, per-joint max \|τ\| and % of steps saturated with the jointlog rule, outcome, world, payload, policy file name and sha256) |
| `substeps.csv.gz` | 2 kHz q, dq, τ, τ wanted, same format as the clips |
| `dash_side.png` | ~10 side-view MuJoCo renders over the whole run (always the start, the 100 m brake point and the final rest), labelled with distance, time and speed. Each panel has the paths of the traced points drawn on it, projected with the render camera itself. Under them: height vs distance for all traced points (vertical exaggeration in the axis label), with the panel positions and the 100 m line marked |
| `dash_gait.png` | side-view gait plot (see **Gait clips** below) of the whole run, one block per 1 m/s band of forward speed while accelerating and cruising, and braking as its own last block. The plotted points, with speed and phase, are also in `dash.json` → `gait_side_body_cm` |
| `dash.mp4` | side-view tracking video, 30 fps (needs `imageio` and `imageio-ffmpeg`; skipped with a note in `dash.json` otherwise) |

Traced points: CoM (black), base centre (grey), payload CoM (magenta, if loaded), and per leg the hip (abduction joint, solid), knee (calf joint, dashed) and wheel centre (dotted). Leg colours: FL orange, FR sky blue, RL green, RR vermilion (colour-blind safe).

The **Capture** tab lists each finished dash with its numbers and a thumbnail of `dash_side.png` (click for full size), plus links to the gait plot, JSON and video.

## Gait clips

**Gait clip** in the top bar (key **G**) plots the last **5 s** (length set in the Capture tab, 1–30 s) as a side view of every leg in the robot's own frame. The body frame is used, so roll, pitch and yaw are removed and the orientation never changes: x forward, z up, the leg's hip (abduction joint) at 0,0. These are the same points as the Legs tab side views.

- **Grouped by forward speed:** one block per 1 m/s band (a band needs at least 0.2 s of data), because the policy follows the same gait at the same speed. Points from different moments in the same band are pooled.
- **One panel per leg:** a scatter of the knee (oranges) and the wheel centre (blues). Each dot is one 50 Hz step, and the colour shows how many steps fell in its 0.5 cm cell. A thin grey line joins the dots in time order, so one gait cycle is one loop. A faint line shows the median leg pose.
- **Last panel:** the wheel-centre loops of all four legs on top of each other (leg colours as in the dash).
- **The same axes every time** (−45…45 cm forward, −45…5 cm up), so clips taken at different moments or with different policies compare directly.
- **Files:** written in the background to `logs/<session>/gait/gaitNNN_t<time>/`: `gait.png`, and `gait.json` with the points (cm, body frame) for each leg's knee and wheel, plus time, command and speed, ready for curve fitting.

## Self-collision clearance

On the main screen, under Events, two graphs show how close the robot's own parts are to touching. Each value is the surface-to-surface gap in cm, from MuJoCo's `mj_geomDistance` on the robot's collision shapes. Negative means overlapping.

- **wheel ↔ wheel gap:** the six wheel pairs.
  - Solid lines: same side (FL-RL, FR-RR).
  - Dashed lines: same axle (FL-FR, RL-RR).
  - Dotted lines: diagonal (FL-RR, FR-RL).
- **closest parts per leg pair:** for the same six leg pairs, the smallest gap between any of their thigh, calf or wheel shapes. The white dotted line is the closest calf or wheel to the trunk.
- The orange dashed line is 2 cm and the red one is 0. The heading shows the closest pair right now, e.g. `closest 1.4 cm RL_wheel | RR_calf`.
- Gaps beyond 50 cm show as 50.
- `telemetry.csv` gets the same values as `gap_wheel_*_cm`, `gap_legs_*_cm`, `gap_legs_trunk_cm` and `closest_pair`.

## Floor projection (top view) and leg side views

Both are on the main screen, under the clearance graphs. The joints shown per leg are **hip** (○, abduction joint), **thigh** (□, hip-pitch joint), **knee** (◆, calf joint) and **wheel** (●, axle; filled = on the ground). Colours: FL blue, FR pink, RL green, RR yellow. Knees and wheels leave 1 s fading trails.

**Top view (heading frame):**
- The origin is under the base and forward is up; yaw is removed, roll and pitch are kept.
- Rings every 10 cm; the plot grows if anything is beyond 60 cm.
- It also shows the trunk outline, the whole robot's centre of mass (✚) and the support polygon of the wheels on the ground (shaded).
- The heading readout gives the COM's distance inside the support polygon, or **OUTSIDE** it, and how many joints are outside their limits.

**Leg side views:** four square panels, FL / FR / RL / RR.
- Each is in the robot's body frame, seen from the side: forward to the right, up is up.
- That leg's hip joint is fixed at the origin; thigh, knee and wheel move around it.
- The faint circle is the wheel's real size, and the grid is 10 cm.
- All four panels use the same scale.

**Standing reference and limits:**
- The standing position of each thigh, knee and wheel relative to its own hip is averaged 0.5–1.0 s after each spawn. **Set standing reference** (under the top view, or in the Events tab) takes the current pose instead.
- A dashed circle around each standing position is drawn in both views. Its radius is set in the boxes under the top view: thigh / knee / wheel, defaulting to 3 / 8 / 12 cm, remembered by the browser. In the top view it moves with its hip.
- A joint outside its circle gets a red ring and its circle turns red. In each view this uses the 2-D distance in that view.
- The side-view heading lists each leg's 3-D distance from standing (`th` / `kn` / `wh`), red above the limit.

**`telemetry.csv` columns:**
- `floor_<leg>_<hip|thigh|knee|wheel>_<x|y>_cm`: top view, heading frame.
- `floor_com_x_cm`, `floor_com_y_cm`.
- `leg_<leg>_<thigh|knee|wheel>_<x|y|z>_cm`: body frame, relative to that leg's hip.
- `dev_<leg>_<thigh|knee|wheel>_cm`: 3-D distance from standing, empty until the reference is taken.


## Joint-limit log

Every session also records each time a joint hits one of its limits, whether or not the joint page is open.
Two files go in the session folder:

- `joint_events.jsonl`: one line per episode, written when it ends. Each line holds the joint, the limit kind, start and end time, duration, the policy steps it was true (`hits`), the worst value, and the command and body speed at the start and at the worst moment. It also lists any tilt or self-collision event open at the same time, plus the world, payload and policy.
- `joint_summary.json`: per joint and kind, the count, total seconds, % of driving time, the longest episode and the worst value. It is rewritten every 5 s and at the end.

| kind | condition (same thresholds as the joint page's red / orange borders) |
|---|---|
| `torque_saturated` | the PD controller asked for more than the motor window allows at the current speed, so the applied torque was clipped by more than 1 % of peak torque |
| `drive_lost` | \|ω\| ≥ no-load speed: no drive torque left in the direction of motion |
| `past_corner` | \|ω\| ≥ corner speed. Bench curve: 9.94 rad/s (calf 4.97), where driving torque starts to fall. Simulator law: 2 × no-load, the motor can only brake |
| `near_hard_stop` | leg joint within 0.02 rad of its MJCF range end |
| `outside_soft_limit` | leg joint outside the training soft limit |
| `wheel_over_max` | wheel above its real top speed of 40 rad/s |

An episode ends after the condition has been false for 0.1 s, so flicker at a threshold counts as one episode. When a world closes, the terminal prints the top 5 joint and kind pairs by time.

Read the log later:

```
python drivelab_simulator/jointlog.py drivelab_simulator/logs/<session>                   # one session
python drivelab_simulator/jointlog.py drivelab_simulator/logs --joint calf                   # all sessions, calves only
python drivelab_simulator/jointlog.py drivelab_simulator/logs --kind drive_lost --top 30
```

## Payloads

Use the **Payload** box in the controls, then **Apply (respawn)**. **Randomize** draws a mass of 6–10 kg and a random COM offset. Command-line equivalents: `--payload 8 --payload-type water --payload-y 3 --payload-z 7`.

Every payload is mounted on the trunk as child bodies, the organisers' own convention, so it never collides with anything and the policy's 16 joints are untouched. Moving parts get their own joints after the robot's.

**COM placement:** the organisers' nominal mount (10 cm above the base origin, the top of the training band) plus your offset:
- x: −5 … +5 cm (fore/aft)
- y: −7 … +7 cm (left/right, + = left)
- z: 0 … +14 cm (up)

Anything above the nominal 10 cm is outside what training saw.

| Type | What it models |
|---|---|
| rigid | bolted crate: fixed mass, fixed COM |
| loose box | unsecured box on a tray: slides on Coulomb friction (μ 0.35) and slams into stops ±4 cm away |
| water | 1–3 jerry cans, partly filled (default half full); see below |
| spring | load on a flexible strap or mast: spring hinges, 3 Hz, damping ratio 10 %, ±15° sway |
| sandbag | shifting granular load: heavy damping and friction, nudged by a slow random force, so its COM creeps and settles |

**The water model.** It's the standard equivalent-mechanical model of the first sloshing mode in a rectangular tank (Abramson, NASA SP-106):
- **Sloshing frequency:** `ω₁² = (πg/L)·tanh(πh/L)`.
- **Sloshing mass:** `m₁ = m_water·8L/(π³h)·tanh(πh/L)`. It rides on spring-damper slides (damping ratio 3 %); the rest is rigid.
- **Slams:** wave run-up is capped at 25 % of the tank length. Hitting the cap is a slam, a jerk.
- **Irregular sloshing:** surface break-up is added as a random force on the sloshing mass. `chaos` sets its size (0–1), and it's stronger while the water moves.
- **Example:** 8 kg in one half-full can gives about 2.7 kg sloshing at 1.6 Hz fore/aft and 2.2 Hz sideways.

**On screen:** the HUD shows the payload, its live COM in the base frame, the moving parts' displacement and the slam count, and a "payload motion" graph appears. The payload's settings are saved in event reports and `telemetry.csv`.

## World library (w05–w20)

Build them once (rebuild any time; everything is seeded, so the same worlds come out). They're written to `drivelab_simulator/worlds/`, which DriveLab reads by default (`--out` and `--worlds` put them elsewhere):

```bash
python drivelab_simulator/make_worlds.py --check          # all of them, plus a compile check
python drivelab_simulator/make_worlds.py --only w16 w18   # just some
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
| w19_ramp_15deg | the whole ground is one endless 15° ramp (27 % grade), μ 0.8. The robot spawns level facing uphill and settles onto it |
| w20_ramp_25deg | the same at 25° (47 % grade) |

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

**Limits:** these are models, not grains or fluid. There's no slip-sinkage, no splash or bow wave, and no ruts left behind. Worlds marked "physics" above only work in DriveLab: in the organisers' own driver the soft ground is only a picture (the robot drops to the hard layer under it) and water does nothing.

## Evaluation

The **Evaluation** page (header button, or `http://127.0.0.1:8770/eval`) runs short tests on any policy, one at a time or
all together, and writes a one-page report for each. Each test is a fixed slice of the full protocol behind the PR reports,
with the same cases and seeds for every policy, so its numbers compare across policies and with the cluster reports. The
full protocol runs only on the cluster.

Pick the policy (the one being driven is filled in) and the number of workers, then press **Run**. One evaluation runs at a
time and the rest wait in a queue. Evaluations run at low CPU priority so driving stays real-time; **Pause** freezes one
without losing anything. **Open report** shows the result; reports stay in `drivelab_simulator/eval_runs/`.

| Test | What it runs (all on flat ground unless stated) | Runs | Time (5 workers) |
|---|---|---|---|
| Braking | from every speed (−1 to 8.5 m/s) to zero and into −1 m/s; again after a 14 s run-up at 6–8.5 m/s | 25 | ~4 min |
| Command combinations | −1 to 8.5 m/s, straight and turning; straight runs on grass and gravel; 15° and 25° ramps up and down | 123 | ~17 min |
| Payloads | none; 10 kg rigid in the middle, 14 cm up and at a corner; 10 kg of water, a loose box and a sandbag | 105 | ~5 min |
| Latency | 0, 10 and 40 ms on the motor commands; 5, 10 and 20 ms on the sensor readings | 90 | ~5 min |
| Pushes | 250 N for 0.1 s at mid-height from 12 points around the body, standing and cruising at 4 m/s | 24 | ~2 min |
| Noise build-up | 30 s of random driving, three seeds, with and without the training sensor noise | 6 | ~2 min |
| 100 m dashes | a scripted 100 m dash on flat, grass and gravel: time, top speed, path | 3 | ~2 min |
| Filtered tilt | gravity read from a simple attitude filter instead of the true tilt | 15 | ~2 min |
| **Run all short tests** | everything above in one report | 391 | ~40 min |

Payloads, latency and filtered tilt use the same 15 commands: −1, 0, 1.5, 4 and 8.5 m/s, each straight, with 0.5 m/s
sideways and with a 1 rad/s turn. Times were measured on one laptop on 2 Dec; they grow if you drive at the same time.

From a terminal:

```bash
python drivelab_simulator/evaluation/evaluate.py --list                              # tests, run counts, time estimates
python drivelab_simulator/evaluation/evaluate.py braking                             # submission/final.pt
python drivelab_simulator/evaluation/evaluate.py full --policy path/to/final.pt      # all short tests in one report
```

**The report** (`REPORT.html`) opens with the findings, then events, stability, erraticness (with the method drawn step
by step), vibration and noise build-up, jerk, gait, path, payloads, latency, pushes, motors and torque, DriveLab pictures
and clips, and the method. Section 0.3 explains how to read the graphs: scales, units, command signs, terrain names and
frames. Every axis carries its name and unit, and the report lists any figure that does not.

**Gait shapes in two frames.** Each gait shape is drawn in the robot's frame, with the hip as the origin, and in the
ground frame, with the hip held still only in the forward direction and the ground at height 0. The second shows how
high each wheel really lifts and where it touches.

**Disk.** Raw per-run data takes about 0.45 MB per run (about 170 MB for all short tests) while the report is built. It
is deleted afterwards unless *Keep raw data* is ticked; the report, the per-run numbers (`metrics_all.json`) and the
clips stay. **Delete** on the page removes a whole evaluation folder. With the disk full the report stops part-way, and
`run.log` in the evaluation folder ends with `No space left on device`.

Extra packages for the evaluation: `matplotlib`, `scipy`, `pillow`, `imageio` and `imageio-ffmpeg` (see `teammate/requirements.txt`).

## Full test case list (cluster only)

`drivelab_simulator/evaluation/protocol_cases.csv` lists every test case of the PR test protocol, the same list for every policy so the
reports compare: **11,119** cases. New cases are always added after the existing ones, so ids never change.
Since v7 (5 Dec 2026) no case goes beyond the problem statement + 20 % (pushes at most 300 N, payload at most 12 kg): the
old 350 N pushes of blocks D and Q became 200 and 300 N, and payload P12 went from 15 to 12 kg, in place, so ids and counts are unchanged.

| Ids | Protocol | Block | Cases | What |
|---|---|---|---|---|
| 0-5819 | v2 | A1-H, El | 5,820 | command grids, payloads, delays, pushes, braking, noise, dashes, filtered tilt (the original reports) |
| 5820-6061 | v3 | I | 84 | holes and bumps up to 3, 6 and 10 cm, sparse and dense, with varied size and depth |
| | v3 | J | 24 | terrain changes within one world (flat, grass, low friction, rough ground, holes, a 10° climb) |
| | v3 | K | 36 | concave and convex runways (5°, 10°, 15° cross slope), straight commands and brakes only |
| | v3 | L | 65 | continuous step up / step down: 3, 6, 10 cm steps, 0.6 and 1.5 m periods, 25/50/75 % duty, two randomly varied |
| | v3 | M | 33 | holes, bumps and steps on 15° and 25° ramps |
| 6062-9991 | v4 | N | 546 | the full 273-command grid on grass and gravel |
| | v4 | O | 2,184 | the full command grid on 8 pothole and bump worlds (6 and 10 cm), 110 x 80 m |
| | v4 | P | 432 | turns and sideways on all step waves and shallow holes |
| | v4 | Q | 768 | pushes of 250 N at 48 points, and 200 and 300 N at 24 centre and top points, on grass, gravel and 15° ramps |
| 9992-11118 | v5 | R | 1,127 | the 4-7 m/s regime: every command from 4 to 7 m/s in 0.5 steps, held 12 s, with turns, sideways, 8 payloads, pushes up to 300 N, delays, brakes, holes, bumps, step waves and loose objects on the floor (all features at most 10 cm) |

One row per case: id, protocol, test block, terrain (kind, description, world size, slope, robot heading, feature height,
density, step period and duty, cross slope, surface changes), command (vx, vy, wz), hold and brake times, repeat and seed,
payload, motor and sensor delay, sensor noise, filtered tilt, push (force, phase, time, place, direction) and dash length.
Worlds of v3 to v5 are generated from code with fixed seeds (`drivelab_simulator/evaluation/terrains_v3.py`); on them the low-body event
measures height above the local ground. Reports that include them get section 14b (terrain features and what happens at each
change of terrain) and section 14c (the 4-7 m/s regime).

The complete set was only ever run on the GPU cluster (about 30 minutes per policy with many jobs in parallel); it is **not**
included in DriveLab or the back-tester as a complete run. DriveLab's Evaluation page runs short, fixed subsets of these
same cases (the `id` column matches the ids in each evaluation's `selection.json` and `metrics_all.json`).

## Output

- Every session (each start, reset or world switch) writes `logs/<time>_<world>/telemetry.csv` (now also with each joint's target and torque window): 50 Hz, command, pose, position, body velocity, rates, rpy, tilt, fall, contacts, and q/dq/τ/action for all 16 joints.
- Fall means tilt ≥ 70°, the challenge limit. The banner tells you to press Reset.
