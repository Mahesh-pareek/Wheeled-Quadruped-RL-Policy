# DriveLab: our backtester

This folder is **DriveLab**, a testbench for DHAV-Hy deploy policies, plus the backtester we built on top of it.
It came in as a zip bundle. This document records:

1. how DriveLab works (from reading every file),
2. what was changed or added in this repo,
3. how each item on the whiteboard sketch was handled,
4. **every assumption made**, and the open questions they leave.

The user manual for the live tool is [`README.md`](README.md).

---

## 1. Quick start

From the repo root, in the `dhav` conda env (mujoco 3.10.0, torch, numpy, pyyaml, matplotlib):

```bash
python drivelab/make_worlds.py --check                 # once: builds w05–w19 into drivelab/worlds/
python drivelab/teammate/setup_check.py --repo . --worlds drivelab/worlds --policy submission/final.pt

# backtester (headless, scripted, writes a report)
python drivelab/backtest.py sprint                     # 100 m dash on the football field
python drivelab/backtest.py sprint --vx 0.3            # controlled run at a set speed
python drivelab/backtest.py sprint --world flat --payload 10
python drivelab/backtest.py push --push-n 250 400 600  # lateral push mid-sprint, one run per force

# live testbench (browser, laptop or phone)
python drivelab/drivelab.py --policy submission/final.pt
```

Reports land in `drivelab/logs/backtest/<time>_<test>_<world>/report.html`. `logs/` is gitignored.

---

## 2. What DriveLab is (as received)

### 2.1 The idea

DriveLab runs a deploy policy (`final.pt` with `deploy.yaml` next to it) in MuJoCo, **with the organisers'
own physics setup**, so what you test is what the evaluator scores. You can drive it live from a laptop or
phone, or (new) script it with `backtest.py`.

### 2.2 Files

| File | Lines | What it does |
|---|---|---|
| `drivelab.py` | ~810 | `Sim`: one episode. Built by the organisers' `build_context()` from `scripts/sim2sim_mujoco_dhav1w.py`, stepped by `Sim.step()`, a line-by-line copy of their `_rollout` loop. `Lab`: server state, session logging, events. HTTP server (no framework) that streams state as Server-Sent Events at about 50 Hz. |
| `events.py` | 453 | Event detectors that run after **every 0.5 ms physics substep**: self-collision, and tilt / pitch beyond a threshold from the robot's own standing attitude. Each event gets a folder with MuJoCo photos, the browser view, `event.json` and `report.html`. |
| `media.py` | 432 | Soft ground and water as extra forces (`xfrc_applied`) on every substep: Bekker–Wong terramechanics for sand / gravel / mud / snow, buoyancy and drag for water, river current. Only active in worlds that declare a `drivelab_media` block. |
| `make_worlds.py` | ~900 | Seeded generator for the world library w05–w19 (MJCF files that `<include>` the robot). |
| `web/index.html`, `web/app.js` | 289 + 827 | Browser client: three.js 3D view, attitude inset, plots, sticks / keyboard / gamepad, cruise, pose, payload, kicks, events list. |
| `web/joints.html`, `web/joints.js` | 97 + 250 | Joint monitor: q / ω / τ for every joint with physical and software limits, and torque–speed diagrams. |
| `teammate/setup_check.py` | 131 | PASS / FAIL check of packages, organisers' files (sha256), worlds and a 2 s policy run. |
| `teammate/requirements.txt` | | Package list. The bundle also had a `teammate/CLAUDE.md` setup guide for an AI assistant; it is not committed because this repo keeps `CLAUDE.md` files local. Its setup steps are covered by §1 and §2.5. |
| `tools/make_bundle.sh` | 17 | Builds the teammate zip from the author's laptop (still uses the author's paths; not needed here). |

### 2.3 The physics loop (`Sim.step`)

Per 50 Hz policy step:

1. Build the observation exactly like the evaluator: command, base angular velocity (scaled), projected
   gravity, joint positions relative to default (wheels zeroed), joint velocities (scaled), last action,
   optional pose command. Per-term clips from `deploy.yaml`, history stacking, first-step back-fill.
2. Run the policy, replace non-finite actions with 0, apply the raw-action clip.
3. Convert to targets: position joints = default + action × scale, wheels = action × scale; clip to the
   per-joint target limits.
4. `decimation` (40) substeps of 0.5 ms: PD torque → the organisers' DC-motor torque–speed clip
   (`scripts/_actuator.py`) → `mj_step`.

DriveLab adds nothing to this loop. No motor noise, no command filter, no ramp. Its only additions are an
optional velocity kick, the soft-media forces, and (new) hooks around each substep.

### 2.4 Live features

- Commands are applied exactly as sent. A 0.5 s deadman zeroes a stale non-zero command.
- Stick full-scale defaults to the trained envelope from `deploy.yaml` (`twist_command`). A checkbox
  allows going beyond it.
- **Fall** = tilt ≥ 70° (tilt = angle between body z and world z).
- Events: self-collision (any robot–robot contact MuJoCo generates), and roll / pitch more than 18° from
  the standing attitude (measured 0.5–1.0 s after spawn).
- Telemetry CSV at 50 Hz per session: command, pose, position, velocities, attitude, contacts, and q / dq /
  τ / action / target / torque window for all 16 joints.

### 2.5 Check against this repo

`setup_check.py` passes here: the robot model, `dhav1w_constants.py`, `sim2sim_mujoco_dhav1w.py`,
`_actuator.py` and `_scene_load.py` in this repo match the hashes DriveLab was built against. All 14
original worlds compile, and the policy in `submission/` runs at about 2.5× real time on this Mac.

---

## 3. What changed in this repo

### 3.1 Changes to the original files (small, backward compatible)

| File | Change | Why |
|---|---|---|
| `drivelab.py` | `Sim.step()` takes an optional `before_substep` hook, called after the media forces and before `mj_step`. | The push test must add a force on every substep of the push window without the media code wiping it. |
| `drivelab.py`, `backtest.py` | On macOS, set `MUJOCO_GL=glfw` if it isn't set. | The organisers' driver sets `MUJOCO_GL=egl` when there's no `DISPLAY`. EGL doesn't exist on macOS, so `import mujoco` failed and nothing started. The driver lets an explicit value win. |
| `drivelab.py` | `--repo` default is the repo DriveLab sits in; `--worlds` default is `drivelab/worlds`. | The old defaults were the author's own folders (`~/detours/...`), which don't exist here. |
| `drivelab.py` | New `organisers_flat()`: if `scene_flat.xml` is missing, build it with the organisers' `scripts/_scene_builder.py`. Used by the live server and `backtest.py --world flat`. | The flat scene is generated and gitignored, so a fresh clone doesn't have it. Found by testing a clean checkout. |
| `make_worlds.py` | `--out` / `--robot-xml` default to `drivelab/worlds` and this repo's robot. Adds w19 and `--field-mu`. | Same reason; the new world. |
| `README.md` | Run commands and defaults updated; w19 listed; pointer to this document. | It described the author's paths. |
| repo `.gitignore` | Adds `drivelab/worlds/`. | Generated files; `logs/` was already ignored. |

### 3.2 New files

| File | What it is |
|---|---|
| `backtest.py` | The backtester: scripted sprint and push runs, figures and an HTML report. |
| `metrics.py` | `Recorder`: everything the report measures (definitions in §5). |
| `document.md` | This file. |
| `worlds/` (generated) | The world library. Rebuild with `make_worlds.py`; ~15 MB and seeded, so it is gitignored (`drivelab/worlds/` in the repo's `.gitignore`). The generator is committed. |

### 3.3 Not in the bundle

- **w01–w04** are mentioned throughout (README, the bundle's setup guide, `make_worlds.py`) but were not in the
  zip; the bundle's `worlds/` folder was missing. They can't be regenerated with `make_worlds.py`.
- The bundle's setup guide refers to an exporter `iterations/it10_heading/export_it10.build` for
  372-input policies. That path doesn't exist in this repo.

---

## 4. The whiteboard sketch, item by item

The sketch had two columns: terrain / tests on the left, measurements on the right. Each item is marked
**done**, **partly done** or **open**, and the "how" column says what was built. Interpretations are flagged
**[interpretation]** and collected again in §6.

### 4.1 Left column: terrain and tests

| Sketch item | Status | How |
|---|---|---|
| **Sprint** | done | `backtest.py sprint`: stand with a zero command for `--settle` s (1 s), then step the command to `(vx, 0, 0)` and hold it until the base is 100 m along its spawn heading, it falls, or a timeout. vx defaults to the top of the trained envelope (`deploy.yaml`). The problem statement says the dash starts from a standing pose. |
| **Sandy (–)** | already there | w05_beach (dry, wet and soft sand) and the sand strips in w17 already exist, with Bekker–Wong soil forces. The "(–)" wasn't clear **[interpretation: not changed]**. The beach is 62 m long, so a sprint there ends at the end of the sand: use `--finish 60`. |
| **Football field (bumps, potholes, grass)** | done | New world **w19_football_field**: 125 m × 8 m grass heightfield, long-wave unevenness, 10 bumps and 10 potholes of 5–10 cm with smooth cosine profiles, placed near the sprint line between 10 m and 100 m, no overlaps, 10 m marks. Sources: the problem statement ("open ground (like a football field)", "up to ~10 cm obstacles") and the organisers' answer that the obstacles are gradual (bumpy road, pothole) and rare. The numbers they don't give are assumptions (§6). It's the default `backtest.py` world. |
| **↓ Humidity control** | partly done | Humidity can't be simulated directly. The closest physical effect available is grass friction, so w19 takes `--field-mu` (default 0.55). **[interpretation]** Which friction values "dry" and "wet / dewy" grass should have is open (§7). |
| **Jumps [?]** | open | Not built. The policy interface has no jump command (vx, vy, wz plus optional pose), and the sketch marks it with a question mark. |
| **Testing drift** | done | Every sprint reports lateral offset from the spawn line, maximum offset, heading change, and veer per 10 m with vy = wz = 0 commanded; plus a path and heading figure. |
| **Controlled run / sprint** | done | `--vx` sets any constant speed. Above the trained envelope needs `--unlock`, like the live tool's checkbox. |
| **⇒ Extreme fall test?** | partly done | `backtest.py push`: a horizontal force perpendicular to the heading on the base, `--push-n` N for `--push-dur` s (default 250 N, 0.1 s, the values in the problem statement), when the base passes `--push-at` m. Several forces give several runs, so you can step up until it falls. **[interpretation: "extreme fall test" = escalating pushes until a fall]**. Other readings (driving into a ditch, payload far off-centre) aren't built. |

### 4.2 Right column: what to measure

| Sketch item | Status | How (exact definitions in §5) |
|---|---|---|
| **V_max → V_avg** | done | V_max = highest speed along the spawn heading after the command starts. V_avg = 100 m / time to cross 100 m. Also time to 90 % of V_max and the evaluator's body-frame vx. |
| **Vel – wheel** | done | Each wheel's rolling speed ω·r against its centre speed, and the longitudinal slip ratio. **[interpretation: compare wheel speed with how fast the robot actually moves]** |
| **ω – ×12** | done | ω of all 16 joints (12 leg + 4 wheel) as small multiples, with motor no-load speed lines; max \|ω\|, RMS and share of no-load speed per joint in the table. |
| **Joint angle variation through the gait → show how?** | done (as time series) | 12 panels (rows = hip / thigh / calf, columns = legs), q(t) with the MJCF hard stop, the training soft limit and the standing pose; per-joint min, max, range, std and margin to the hard stop. **[interpretation]** The sketch says "angle per gait". A wheeled robot rolling straight has no stepping cycle to cut the data into, so it is shown against time. Colour is one colour per leg everywhere (the sketch's colour note was unreadable). |
| **Leg sketch: ~70°, "θ_max – else disQ", arrow to "fall?"** | done | Attitude figure with roll, pitch and tilt against the ±70° line; margin ε_tilt = 70° − tilt. **[interpretation]** The 70° is read as the problem statement's safety limit ("70 degree pitch or roll angle … indicating a fall and ending your run"). If it meant a leg joint angle, the joint-angle panels cover it. |
| **Relative COM change / weight load during the sprint** | done | Per-wheel normal force, front and left weight share, and the whole-robot COM (payload included) relative to the centre of the four wheel centres, normalised by half wheelbase / half track. |
| **Small sketch of a load on the leg, "– ?"** | open | Unreadable; the per-wheel load above may be what it meant. |
| **ε = distance between the two closest points → near fall** | done (three ways) | ε_self = smallest distance between any two robot collision shapes MuJoCo would let collide (gap between their two closest points). ε_ground = smallest vertical gap from the trunk underside to the ground. ε_tilt = 70° − tilt. **[interpretation]** "Two closest points" fits ε_self literally; "near fall" fits ε_ground and ε_tilt, so all three are reported. |
| **☒ Realistic plots used in industry: papers?** | open | Not researched. The report uses common locomotion plots: velocity tracking, attitude against the limit, joint traces with limits, torque–speed operating points, load transfer, power and COT. No paper was checked to confirm "industry standard". The box was crossed on the sketch; it's unclear whether that means "done" or "skip". |
| **⇒ Actuator modeling?** | done (as measurement) | DriveLab already uses the organisers' DC-motor model. The report adds torque–speed scatter on the motor envelope per motor type, and the share of samples where torque is on the window edge (saturated) per joint. Changing the actuator model wasn't attempted. |
| **⇒ COT?** | done | CoT = E / (m·g·d), the first formula in the problem statement (the second, P / (m·g·v), is the same thing at constant speed). E = mechanical work Σ\|τ·ω\| over all 16 joints, the same definition as `scripts/_analytics.py`. d = path length of the base. Reported with robot mass and with robot + payload mass, because the problem statement doesn't say which (§7). Electrical energy isn't computable: motor kt and winding resistance aren't known. |

---

## 5. Measurement definitions (`metrics.py`)

All times are seconds since the command started. "Spawn frame" = base position and heading at the end of the
settle period.

| Quantity | Definition | Rate |
|---|---|---|
| forward speed `v_fwd` | base linear velocity (world) · spawn heading | 50 Hz |
| body vx `vx_b` | the evaluator's `root_link_lin_vel_b` x component | 50 Hz |
| V_max | max of `v_fwd` after the command starts | |
| V_avg | finish distance / time to reach it, interpolated between samples. If it didn't finish: distance / time, with a note | |
| drift | lateral offset `y` in the spawn frame (+ = left), heading change, veer = 10·y/x at the end | 50 Hz |
| roll, pitch | organisers' `_rpy_from_rot` | 50 Hz, and every substep for the maximum |
| tilt | acos of the body-z / world-z dot product | every substep |
| fall, rule A | tilt ≥ 70° (DriveLab's rule); ends the run | every substep |
| fall, rule B | \|roll\| ≥ 70° or \|pitch\| ≥ 70° (problem-statement wording); reported, doesn't end the run | every substep |
| joint q, ω, τ | `qpos`, `qvel`, applied torque after the motor clip | 50 Hz |
| soft limit | hard range × `soft_joint_pos_limit_factor` (0.9) from `dhav1w_constants.py`, the same as the joint monitor | |
| saturated | τ within 2 % of peak torque of the motor window edge at the current ω (same test as the joint monitor) | 50 Hz |
| rolling speed | (ω_wheel × r·ẑ) · heading, ω from `mj_objectVelocity`, r = wheel geom radius (0.086 m) | 50 Hz |
| slip | (rolling − centre speed) / max(\|rolling\|, \|centre\|, 0.05 m/s); + = spinning faster than travelling | 50 Hz |
| wheel load | Σ contact normal force between the wheel and non-robot geoms, plus the Bekker load on soft media, averaged over the 40 substeps of the policy step | substeps, averaged |
| COM offset | `subtree_com` of the robot minus the mean of the 4 wheel centres, in the heading frame | 50 Hz |
| ε_self | min over robot shape pairs (not the same body, not parent–child, contype/conaffinity compatible; 438 pairs) of `mj_geomDistance`, cut off at 0.25 m. See the fix below. | 50 Hz |
| ε_ground | min over the 8 corners of each trunk box of a downward ray to the first solid non-robot geom | 50 Hz |
| energy | Σ_joints ∫\|qfrc_actuator·qvel\| dt, also positive work only, also legs / wheels | every substep |
| CoT | energy over [command start, finish or end] / (m·g·path length over the same window) | |

**Fix in ε_self:** in MuJoCo 3.10, `mj_geomDistance` on box–box pairs sometimes returns 0, or a spurious
negative value, while its own closest points are centimetres apart. At rest the trunk–thigh gap is 41.6 mm,
yet single steps reported 0 and −44 mm. `metrics.py` trusts a value ≤ 0 only if MuJoCo really has a
contact for that pair; otherwise it uses the distance between the returned closest points.

**Not distance queries for the ground:** `mj_geomDistance` against heightfield terrain returned meaningless
values (−0.6 m with the robot standing), so ε_ground uses rays instead.

---

## 6. Assumptions

Each item here is a choice not given by the problem statement, the organisers or the code.

**Sketch interpretations**

1. "Sandy (–)": left as the existing sand worlds; the "(–)" wasn't acted on.
2. "Humidity control" means grass friction. Only a friction knob was added.
3. "Extreme fall test" means escalating lateral pushes until a fall.
4. "Vel – wheel" means wheel rolling speed against body speed, and so slip.
5. "Angle per gait" is shown against time, because rolling has no stepping cycle.
6. The 70° on the leg sketch is the body tilt / roll / pitch safety limit.
7. ε is computed three ways (self, ground, tilt); see §4.2.
8. Colour encodes the leg, one colour per leg in every figure.

**Football field (w19)** — only "football field", "≤ ~10 cm", "gradual" and "rare" come from the sources

9. Grass friction 0.55, rolling 0.015, soft contact (`solref 0.035 1.1`, `solimp 0.85 0.95 0.01`), copied
   from DriveLab's own grass in w11 and w17. Not measured on a real field.
10. Long-wave unevenness of about ±2–3 cm.
11. 10 bumps (5–10 cm high, 0.5–1.0 m radius) and 10 potholes (5–10 cm deep, 0.3–0.6 m radius), smooth cosine
    profiles, within ±1.5 m of the sprint line, between 10 m and 100 m. "Rare" was read as about one
    feature per 4.5 m of line. They are placed where the robot will hit them, so the test is harsher than a
    field where they're scattered over the whole width.
12. Field 125 m long × 8 m wide, flat start ramping in over 2–6 m.

**Test protocol**

13. Standing start = 1 s of zero command, then a **step** to the full command (no ramp). The real driver will
    push an RC stick, which takes some time; the ramp a human gives isn't known.
14. Sprint speed = the top of the trained envelope in `deploy.yaml` unless `--vx` is given.
15. The push is horizontal, perpendicular to the current heading, at the base body's origin, to the left by
    default. The problem statement gives only "lateral push … 250 N for 0.1 s".
16. Push triggered at 50 m along the course (`--push-at`).
17. Timeout = settle + 3 × finish / vx + 10 s.

**Definitions**

18. Energy E = mechanical work Σ\|τ·ω\| (as in `scripts/_analytics.py`); negative work counted as a cost.
    Positive-only work is reported next to it.
19. Distance d = path length of the base in xy (not straight-line distance).
20. The slip denominator floor is 0.05 m/s, to avoid dividing by zero at standstill.
21. "Saturated" = within 2 % of peak torque of the window edge (DriveLab's threshold).

---

## 7. Open questions (need an answer from the team or the organisers)

1. **Which fall rule?** The problem statement says "70 degree pitch or roll angle". DriveLab uses tilt ≥ 70°.
   They differ: in the first football-field run the robot reached **tilt 72° with \|roll\| 67° and \|pitch\|
   37°**. That's a fall under DriveLab's rule but not under the literal wording. Which does the hardware
   safety use?
2. **CoT mass and energy.** Is m the robot only or robot + payload? Is E mechanical, electrical, or battery?
   On one 5 m run with 10 kg, CoT was 0.369 with robot mass and 0.257 with total mass.
3. **Humidity**: what friction should dry and wet grass get, or did "humidity control" mean something else?
4. **Jumps**: are jumps or step-ups expected at all, given the command interface has no jump input?
5. **Football field layout**: how many bumps / potholes per 100 m, how wide, and are any directly on the
   line?
6. **Sketch items that couldn't be read:** the "–" in "Sandy (–)", the colour note on the joint-angle plot,
   the load-on-leg sketch, and the meaning of the crossed box next to "papers".
7. **Stick ramp**: how fast does the driver go from 0 to full stick? The sprint uses an instant step.
8. **w01–w04**: where are they? They weren't in the zip.

---

## 8. First results (policy currently in `submission/`)

Runs from 13 Nov 2026 on this Mac. Report folders are under `drivelab/logs/backtest/` (local only).

| Run | Result |
|---|---|
| sprint, flat, 5 m, vx 0.5 | finished: V_max 0.50 m/s, V_avg 0.48 m/s; drift 0.56 m left and 8.7° heading in 5 m (1.1 m per 10 m); max tilt 2.8°; ε_self min 41 mm; CoT 0.27 |
| sprint, flat, 5 m, 10 kg | finished: V_avg 0.51 m/s, max tilt 5.2°, CoT 0.37 (robot mass) / 0.26 (total) |
| sprint, w19 football field, 100 m | **fell at 13.3 m** (29.4 s), next to the first pothole (13.3 m) and bump (14.9 m); by then 4.4 m off the line and turned 77° |
| push 250 N, 0.1 s, flat at 8 m | survived (max tilt 4.7°) |
| push 1500 N, 0.1 s, flat at 8 m | fell |

Also visible in the joint-angle figure: **the RR calf sits on its hard stop for the whole run** (range 0.03 rad,
about −0.85 rad against a standing pose of about −1.4 rad), while the other calves move around their standing
pose.

These describe only the policy that is in `submission/` now. Check its `MODEL_CARD.md` for what it is.

---

## 9. Limits and caveats

- **Speed:** about 1.7× real time with the ε checks, 2.3× without (`--no-eps`) on this Mac. A 100 m sprint at
  0.5 m/s is about 2 minutes of wall time.
- **ε_ground on soft-media worlds** is measured to the hard layer under the sand / snow / mud, because the
  visible surface there has no collision. Use the HUD's "body part(s) in the ground" count there instead.
- **ε_ground uses vertical rays** from the trunk corners: it is the vertical gap, not the shortest distance
  when the robot is tilted.
- **Charts are static PNGs** in the report (no hover). Every number is also in `metrics.json` and
  `timeseries.csv`.
- **The live browser UI doesn't show the new measurements** yet; they exist only in `backtest.py` reports.
- **Media worlds still need DriveLab**: in the organisers' driver, sand and water do nothing.
- `tools/make_bundle.sh` still describes the author's own setup (and copies a `teammate/CLAUDE.md` that isn't
  committed here); it isn't needed to run anything here.
