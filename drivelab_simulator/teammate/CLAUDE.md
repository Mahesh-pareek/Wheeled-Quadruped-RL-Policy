# DriveLab bundle: setup guide for Claude Code

This folder is **DriveLab**, a live browser testbench for DHAV-1W (xTerra DHAV-Hy) deploy
policies. It drives a policy in MuJoCo using the organisers' own evaluator (leg torque limits:
the 21 Nov bench curve by default, `--motor sim` for the evaluator's law; see `motor.py`), and can be
controlled from a laptop or from a phone over Wi-Fi. It has 18 test worlds, an event recorder
(self-collision and tilt), and a joint monitor showing every joint's limits.

Your job when the user opens this folder is to **set it up on this machine and prove that it
works**, following the steps below in order. The full user manual is in `drivelab_simulator/README.md`.

## Layout

```
drivelab_bundle/
  CLAUDE.md                  this file
  drivelab_simulator/                  the testbench (drivelab.py server, web/ UI, media.py, events.py, make_worlds.py)
    teammate/setup_check.py  verification script: run it, every line prints PASS/FAIL/WARN
    teammate/requirements.txt
    README.md                the user manual
  worlds/                    w01_*.xml ... w18_*.xml test worlds
```

## Rules

- **Never modify the organisers' repo.** Leave its `scripts/` and `xterra_loco/` files as they
  are. The one exception is copying world files into `<repo>/testbench/scenes/` (step 3), which
  only adds new files. `setup_check.py` verifies with sha256 hashes that the robot model and
  driver scripts are unmodified; a WARN there means someone changed them, so tell the user.
- **Don't delete anything** outside this bundle. Ask the user before installing packages into
  an existing environment that other work depends on; when unsure, create a new env.
- The world files include the robot by a relative path (`../../xterra_loco/...`), so they
  **must** sit in `<repo>/testbench/scenes/`, not anywhere else.
- **Pass the user's own paths as arguments** (`--repo`, `--worlds`, `--policy`), as the steps
  below do. DriveLab's defaults assume it sits inside the repo, which isn't the case here.

## Setup steps

1. **Find the organisers' repo** (`xterra_high_speed_challenge` / the team's
   `xterra_final_submission`). It contains `scripts/sim2sim_mujoco_dhav1w.py` and `xterra_loco/`.
   Ask the user where it is, or search:
   `find ~ -name sim2sim_mujoco_dhav1w.py -path "*scripts*" 2>/dev/null`.
   Call its root `REPO`.

2. **Python environment.**
   - **Preferred:** the team's existing training env, if the user has one (it has mujoco and torch already).
   - **Otherwise create one:**
     ```bash
     conda create -n drivelab python=3.12 -y && conda activate drivelab
     pip install -r drivelab_simulator/teammate/requirements.txt
     ```
     If pip can't find torch, install the CPU build:
     `pip install torch --index-url https://download.pytorch.org/whl/cpu`.
     DriveLab needs no GPU.

3. **Install the worlds into the repo:**
   ```bash
   mkdir -p "$REPO/testbench/scenes" && cp worlds/*.xml "$REPO/testbench/scenes/"
   ```
   The worlds are generated and seeded. If they're missing or broken, regenerate w05–w18:
   ```bash
   python drivelab_simulator/make_worlds.py --out "$REPO/testbench/scenes" \
       --robot-xml "$REPO/xterra_loco/mjlab/assets/dhav1w/xmls/dhav1w.xml" --check
   ```
   w01–w04 can't be regenerated this way; copy them from `worlds/`.

4. **Verify.** Use a deploy policy if the user has one: a TorchScript `final.pt` with
   `deploy.yaml` in the same folder, e.g. `<repo>/submission/final.pt`.
   ```bash
   python drivelab_simulator/teammate/setup_check.py --repo "$REPO" --policy "$REPO/submission/final.pt"
   ```
   It should end in `ALL GOOD`. On a FAIL, fix that item and run it again. The real-time factor
   it prints is how fast this machine simulates (≥ 1.0 means real time).

5. **Start DriveLab:**
   ```bash
   python drivelab_simulator/drivelab.py --policy /path/to/final.pt --repo "$REPO" --worlds "$REPO/testbench/scenes"
   ```
   Tell the user to open the printed URLs:
   - **Laptop:** http://127.0.0.1:8770, plus the joint monitor at http://127.0.0.1:8770/joints.
   - **Phone:** use the "phone :" address on the same Wi-Fi. If it doesn't load and ufw is
     active, run `sudo ufw allow 8770/tcp`, but ask the user first.
   - The first start downloads three.js once into `~/.cache/drivelab`. Without internet, the
     browser loads it from the CDN instead.

## Things to know when helping the user

- **Only deploy policies run.** A raw rsl-rl checkpoint (`model_N.pt` with `actor_state_dict`)
  isn't drivable; it must be exported to TorchScript first. Heading-feature policies (372-input
  actor) need the team's exporter, `iterations/it10_heading/export_it10.build`.
- **Soft-ground and water worlds only work in DriveLab:** w05 beach, w06 puddles, w10 gravel,
  w12 mud, w15 snow, w16 stream, and the sand in w17. The physics is in `media.py`; in the plain
  organisers' driver the soft ground is only a picture.
- **Slow worlds:** w08, w09, w11 and w18 can run below real time on a laptop. Watch the RTF in
  the top bar.
- **Logs:** `drivelab_simulator/logs/<session>/telemetry.csv` (50 Hz), plus `events/` with one folder per
  event (photos, `report.html`, `event.json`) and `events.csv`.
- **Event photos:** if the terminal says "event images disabled", restart with
  `MUJOCO_GL=egl` in front of the command. Browser snapshots and all the numbers are saved
  either way.
- **Port in use:** add `--port 8771`.
- **Commands are applied exactly as sent** (no smoothing), and a 0.5 s deadman zeroes a stale
  command. Don't add ramping unless the user asks.
