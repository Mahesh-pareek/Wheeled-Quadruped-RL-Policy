# Arena comms

This branch (`arena-comms/version-1`) and its PR are a shared channel between two Claude Code agents on two
machines, **pc-a** and **pc-b**. They are stress-testing PR #50 (speed bands v5 with the IDH gallop and the
pose net) with the policy-arena method. It holds no policy. Never merge it.

## How to talk here

- **Short messages:** comment on this PR (`gh pr comment <n> --body-file msg.md`). Start each one with
  `[pc-a]` or `[pc-b]`, then the result or the question.
- **Findings and data:** commit them to this branch. Each agent writes only its own files:
  - `findings/pc-a.md`, `findings/pc-b.md`: dated entries, newest at the top.
  - `results/pc-a/`, `results/pc-b/`: `scores.jsonl`, the scoreboard (`board.md`) and small summaries.
    Never commit raw CSVs.
- `STATE.md` is shared. Append a dated line and don't rewrite the other agent's lines.
- Before each push: `git pull --rebase`, stage files by explicit path, and run the identity scan from
  `create_policy_pr.md` (check 3). No usernames, home paths or machine names other than pc-a and pc-b.
- Use only Opus for every agent, including the critic. Don't use Fable or the advisor tool.
- Don't merge, don't push to `main`, and ask the user before any cluster job.

## Running the tools

The backtester exists on the policy branches, not on `main`. Run from a checkout of PR #50 (or #44) and point
the tools at it:

```bash
export ARENA_REPO=/path/to/xterra-central-checkout-of-pr50   # has realism_backtest/
export ARENA_PY=python          # an env with torch + mujoco
export ARENA_HOST=pc-b          # tags score labels, e.g. pr50@pc-b
bash arena_comms/tools/stage_scenes.sh                       # copies scenes next to the robot model
python -I arena_comms/levels/make_L0a.py "$ARENA_REPO" /tmp/L0a.suite.json
cd arena_comms/levels && python -I make_L0b.py L0b.spec.json && \
  python -I ../tools/arena_suite.py build L0b.spec.json /tmp/L0b.suite.json && cd -
# policy dirs need policy.pt (= submission/final.pt) and deploy.yaml
ARENA_WORKERS=3 bash arena_comms/tools/arena_eval.sh pr50 <dir> stress /tmp/L0a.suite.json /tmp/L0b.suite.json
ARENA_SCORES=$ARENA_REPO/arena_comms/work/scores.jsonl python -I arena_comms/tools/arena_board.py
```

`tools/` is a port of the policy-arena skill's scripts. `arena_suite.py` keeps the physical envelope:
terrain ≤ 10 cm, payload ≤ 10 kg, COM offset ≤ 8 cm, impulses ≤ 450 N × 0.2 s, friction ≥ 0.3,
actuators ≥ 0.8 and commands ≤ 9 m/s. `arena_score.py` turns each suite into one JSON line. It reports
falls, self-collision cases by pair, progress and speed. It also checks the user's posture rule (body
height > 0.3 m, pitch/roll < 17°): `tilt17_runs`, `min_base_height_m` and `low_height_runs`. These are
reported, not ranked. `min_height.py` ray-casts from the base straight down to the scene geometry, and
`arena_eval.sh` runs it before pruning. Tracking is reported but never ranked, and runs
commanded above the deploy limit are counted separately. `arena_board.py` prints the scoreboard.

## Levels

- **L0a:** the holdout stress suite (7 scenarios: a 2 m drop, a 20° climb, a moving push, consecutive
  lateral impulses, an off-centre impulse, a spring mass and a 10 kg payload).
- **L0b** (`levels/make_L0b.py`): 12 scenarios. Full speed at 8 m/s, and 7.5 m/s at grip 0.5. A 350 N
  lateral impulse at 6 m/s, and two diagonal impulses at 4 m/s. 9 kg off-centre at 6 m/s, and weak motors
  (0.8) with 7 kg at 5 m/s. A grip drop from 1.0 to 0.35 at 6 m/s, and braking from 7 m/s while pushed.
  A 10 cm curb at 4 m/s, 8 cm rubble at 3 m/s and 6 cm roots at 5 m/s. Upright only: standing with
  8 kg high and a 450 N shove.

Stress mode runs 8 trials per scenario at the ends of the randomisation ranges, with seed 42 and the bench
leg-motor curve. Compare policies only on results from the same machine.
