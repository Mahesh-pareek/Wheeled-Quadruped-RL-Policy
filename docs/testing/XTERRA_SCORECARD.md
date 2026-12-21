# XTerra technical score proxy

The repository has one aggregate policy score, produced by
[`multi_net_policy_training/scripts/scorecard_dhav1w.py`](../../multi_net_policy_training/scripts/scorecard_dhav1w.py). Ordinary
backtester suites report measurements and pass/fail outcomes; they do not
produce a competing mission or suite score. The scorecard uses the battery
from `xterra_scorecard.zip`, with a revised formula that includes COT and
matches the official category split as far as simulation can represent it.

From `multi_net_policy_training/`, after `bash scripts/restore_copies.sh` at the repository root:

```bash
python scripts/scorecard_dhav1w.py --policy /path/to/policy.pt
python scripts/scorecard_dhav1w.py --policy /path/to/policy.pt --quick
```

The full battery selects an operating command from a speed ladder, then runs
100 m dashes, force pushes, yaw-at-speed tests and velocity tracking. The quick
battery reduces the ladder and scenario counts for checkpoint triage; do not
compare quick totals with full totals. Policies may be stock rsl-rl `.pt`
checkpoints or compatible TorchScript exports with a deployment descriptor.

## Single aggregate score

The problem statement assigns 60% to the real test and 25% to hidden
simulation. It also has 5% novelty and 10% technical report, which a simulator
cannot grade. Safety is a pass/fail deployment gate, not an extra 15 points.
The scorecard is entirely simulated, so it is a technical proxy, not an
official score.

```text
per-dash quality = 0.5 * speed quality + 0.5 * signed-COT quality
speed quality    = min(1, 100 m average speed / 4.0 m/s)
signed-COT quality = 1 / (1 + max(signed COT over 100 m, 0))
dash quality    = mean(per-dash quality); failed dashes count as zero

sim quality     = mean(push pass rate, yaw score, tracking score,
                        harsh-dash survival)
technical points (max 85) = 60 * dash quality + 25 * sim quality
total (0–100)   = 0 if safety gate fails,
                   otherwise 100 * technical points / 85
```

The official statement does not publish how the 60% dash result divides
between speed and COT. The 50/50 split, 4.0 m/s speed normalization and
`1 / (1 + max(COT, 0))` mapping are explicit local assumptions. Negative signed
COT does not earn extra credit. The scorecard uses total robot-plus-payload
mass in the COT denominator; the organizer's reference mass convention and
work window still need confirmation.

The safety gate requires the nominal 100 m dash to finish and all scored
250 N push cases to avoid instrumented failures. A failure sets the one
aggregate score to zero; safety contributes no additive points. Instrumented
failures include either roll or pitch at 70 degrees, modeled self-collision,
trunk-ground contact, low base height, and non-finite state/action. Subjective
erratic-motion review still requires a person.

The load cases carry 10 kg, the minimum payload in the end-term guidelines, with
its COM at +14 cm z and three x/y offsets of 7 cm. The two 10 kg push cases count
in the score and the safety gate like the other pushes. Only the combined stress
dash (10 kg, friction 0.5, one tick of action delay, sensor noise) stays a
diagnostic in `runs.csv`. This is scorecard version 4. Version 3 used 5 kg loads
and kept the 10 kg cases out of the score; the leaderboard lists version 4 only.

## Output and interpretation

Each run writes `scorecard.json` and `runs.csv` under
`analysis/scorecard/<run>__<checkpoint>/`. The full leaderboard is
`analysis/scorecard/leaderboard.csv`; quick runs are listed separately in
`analysis/scorecard/leaderboard_quick.csv`. Old scorecard versions are omitted.
`scorecard.json` contains the single
`total` plus its dash and simulation components; `runs.csv` records each case,
its `score_included` flag, raw COT, speed, survival and failure reason. The
ordinary backtester `summary.csv` and `metrics.json` retain per-case raw
measurements, mission/safety pass rates, terrain gates and the per-action
diagnostic judgments. They do not expose another aggregate policy score.

The battery includes a 10 cm bump lane, a ±5 m lane boundary and a simple
heading controller. Payload offsets use the scorecard's interpretation of the
challenge values; the reference frame remains open. Friction values are
controlled sensitivity points rather than measured material distributions.
These assumptions and other open questions are listed in
[`clarifs.md`](clarifs.md) and the measurement details in
[`VELOCITY_METRICS.md`](VELOCITY_METRICS.md).

## Historical archive values

The values below are the cached full-battery version 1 values from
`xterra_scorecard.zip`. They used the old speed-only 60/25/15 formula and are
not comparable with versions 3 or 4. They are retained only as archive context.

| Policy | Old total | Operating command | Nominal 100 m | Falls | Push pass | Yaw | Tracking | Harsh dash survival |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `baseline_1536/model_2600` | 38.44 | 1.5 m/s | 67.16 s | 0 | 1.00 | 0.137 | 0.763 | 0.333 |
| `submission/final.pt` | 17.95 | 2.0 m/s | 59.42 s | 8 | 0.70 | 0.113 | 0.743 | 0.167 |
