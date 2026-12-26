"""The fine-tuning stages (start: pc-b's trot_rollbank_100, 5 Dec, at pc-b's request; recipe = trot_payload_299's
with payload fraction 0.65 and 30 % rolling-bank starts): one checklist item per stage, up to 5 variants per stage (one GPU run each).

Every run starts from the current best checkpoint with pc-b's trot_payload_299 recipe (BASE below, = their scripts/run.sh)
plus the knobs of every stage accepted so far, plus its own variant knobs. A variant changes only knobs aimed at its
stage's item. Knob names are the trainer's (iterations/stride_control/env_cfg.py, iterations/gate.py, rolling_start.py,
surfaces.py); defaults noted where they matter.

Lessons from pc-b's single-knob runs (trot_payload_299/README.md), which shape the variants:
- the net drifts back into a rolling lock at ~2.35 m/s; tracking weight 8 and torque-over-90 % -3 locked by 200-299,
  so stronger versions of those are avoided and every 100 is checked (the early checkpoint is kept);
- 30 % rolling-bank starts with a 4.5-7 m/s command gave the best checkpoint so far (at 100);
- on the bench leg curve the legs saturate near 5.8 m/s, so 6.0 at command 7 is the trot's bar (the blend's sprint does 7).
"""

BANK = {"STRIDE_ROLL_BANK": "warm/bank_handover_v1.pt", "STRIDE_ROLL_BANK_FRAC": "0.3"}

BASE = {  # trot_rollbank_100's recipe: trot_payload_299/scripts/run.sh (BASE + TRACK + ROBUST) + its README's EXTRA
    "STRIDE_ACS": "1", "STRIDE_HEADING_TAU": "20", "GATE_W_GAP": "-1.0", "GATE_W_HIP": "-0.5", "GATE_W_HIPACC": "-5e-6",
    "GATE_W_HIPVEL": "-0.025", "GATE_W_VY": "4.0", "GATE_W_ACC": "-1e-6", "STRIDE_BENCH_MOTOR": "1", "STRIDE_W_TRQ90": "-1.0",
    "XTWC_TARGET": "33", "XTWC_START": "31", "XTWC_MAX": "33", "XTWC_W": "-3", "XTWC_W2": "-20", "STRIDE_ANCHOR": "0",
    "STRIDE_HIDDEN": "1024x512x256", "STRIDE_ROLL_V": "2.0:7.0", "STRIDE_ROLL_WMAX": "30", "STRIDE_CMD_MIX": "1",
    "GATE_W_FREACH": "-2.0", "GATE_FREACH_MIN": "0.10", "GATE_W_HEADING_HI": "-20", "GATE_HEADING_VMIN": "4.0",
    "GATE_W_ROLL": "-2.0",
    "GATE_W_HEADING": "-3.0", "STRIDE_W_TRACKX": "4.0", "STRIDE_SPEED_CAP": "7.5", "STRIDE_TOP_LO": "3.0",
    "STRIDE_ACS_DV": "1.5", "STRIDE_ROLL_FRAC": "0.4", "STRIDE_CTRL_PROGRESS": "3.0",
    "STRIDE_PAYLOAD": "rigid", "STRIDE_NOMINAL_FRACTION": "0.65", "STRIDE_PAY_MAX": "12", "STRIDE_PAY_XY": "0.084",
    "STRIDE_PAY_Z": "0.10:0.268", "STRIDE_PAY_CORNER": "0.3", "STRIDE_FORCE_SHOVE": "0:300", "STRIDE_FORCE_DUR": "0.1:0.15",
    "STRIDE_FORCE_EVERY": "4:8", "STRIDE_FORCE_RAMP": "1", "STRIDE_FORCE_START": "1.0",
    **BANK, "STRIDE_ROLL_HICMD": "4.5:7.0",
}

# item -> variants (name, knobs). Order = the user's checklist order.
STAGES = [
    ("tracking", [   # rollbank 100: 3.13 / 4.30 / 5.40 (pc-b); the progress reward (3.0) pays for speed over the command
        ("prog2", {"STRIDE_CTRL_PROGRESS": "2.0"}),
        ("prog1p2", {"STRIDE_CTRL_PROGRESS": "1.2"}),
        ("trackx6", {"STRIDE_W_TRACKX": "6.0"}),
        ("prog2_trackx5", {"STRIDE_CTRL_PROGRESS": "2.0", "STRIDE_W_TRACKX": "5.0"}),
        ("acs_dv1", {"STRIDE_ACS_DV": "1.0"}),                           # command offsets 1.5 -> 1.0 around the scheduled band
    ]),
    ("speed7", [     # command 7 -> >= 6.0 m/s and 5 m/s within 5 s of a sudden 7
        ("cap8", {"STRIDE_SPEED_CAP": "8.0"}),
        ("toplo5", {"STRIDE_TOP_LO": "5.0"}),
        ("prog4", {"STRIDE_CTRL_PROGRESS": "4.0"}),
        ("bank_hicmd_5p5_7p5", {"STRIDE_ROLL_HICMD": "5.5:7.5"}),
        ("trq90_0p5", {"STRIDE_W_TRQ90": "-0.5"}),                       # more leg torque allowed near the curve
    ]),
    ("nose", [       # |pitch| <= 10 deg at the starts and in the step test (defaults: flat -3.0, ang_vel_xy -0.02)
        ("flat5", {"STRIDE_W_FLAT": "-5.0"}),
        ("flat8", {"STRIDE_W_FLAT": "-8.0"}),
        ("angxy0p05", {"STRIDE_W_ANGXY": "-0.05"}),
        ("angxy0p1", {"STRIDE_W_ANGXY": "-0.1"}),
        ("flat5_angxy0p05", {"STRIDE_W_FLAT": "-5.0", "STRIDE_W_ANGXY": "-0.05"}),
    ]),
    ("motor", [      # leg saturation <= 15 %, wheel > 35 rad/s under load < 1 % (trq90 -3 locked in pc-b's run: not used)
        ("trq90_2", {"STRIDE_W_TRQ90": "-2.0"}),
        ("trq90_1p5", {"STRIDE_W_TRQ90": "-1.5"}),
        ("wheel2_40", {"XTWC_W2": "-40"}),
        ("wheelstart29", {"XTWC_START": "29"}),
        ("acc3e6", {"GATE_W_ACC": "-3e-6"}),
    ]),
    ("robust", [     # no falls, no rolling lock, dips <= 0.5
        ("pay70", {"STRIDE_NOMINAL_FRACTION": "0.3"}),
        ("shove400", {"STRIDE_FORCE_SHOVE": "0:400"}),
        ("bank0p45", {"STRIDE_ROLL_BANK_FRAC": "0.45"}),
        ("surfmix", {"STRIDE_SURF_MIX": "0.15:0.15:0.3:0.2:0.2"}),
        ("shove_often", {"STRIDE_FORCE_EVERY": "3:6"}),
    ]),
    ("knee", [       # lowest knee height >= bar, no self-collision (GATE_W_KNEE: knees kept above GATE_KNEE_MIN)
        ("knee0p5_12", {"GATE_W_KNEE": "-0.5", "GATE_KNEE_MIN": "0.12"}),
        ("knee1_12", {"GATE_W_KNEE": "-1.0", "GATE_KNEE_MIN": "0.12"}),
        ("knee1_15", {"GATE_W_KNEE": "-1.0", "GATE_KNEE_MIN": "0.15"}),
        ("knee2_15", {"GATE_W_KNEE": "-2.0", "GATE_KNEE_MIN": "0.15"}),
        ("gap2", {"GATE_W_GAP": "-2.0"}),
    ]),
]
