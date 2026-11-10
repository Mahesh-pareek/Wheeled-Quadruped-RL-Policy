# Team policy evaluation handoff

Use one shared evaluation harness and the same policy/runtime contract for
every candidate. The policy may come from a different training implementation,
but comparison runs must use the same robot assets, deployment contract,
scorecard version and battery (`full` or `--quick`). The aggregate is a
simulation proxy, not the organizer's score.

## Standard scored battery

From the repository root, run the complete challenge-aligned battery:

```bash
python scripts/scorecard_dhav1w.py --policy /path/to/policy.pt
```

The script writes one `total` (0–100) to
`analysis/scorecard/<run>__<checkpoint>/scorecard.json`, plus a `runs.csv` with
per-condition speed, COT, safety and tracking details. `--quick` is for
checkpoint triage only; quick and full totals are separate comparison sets.

The score uses the published 60% dash and 25% hidden-simulation categories,
normalizing their combined 85 backtestable points to 0–100. Its internal
speed/COT split and normalizations are documented assumptions. Safety is a
pass/fail gate, not an extra point category. Ten-kilogram load cases are
diagnostic only and excluded from the score, per the challenge clarification.
See [the metric formula and limitations](../docs/XTERRA_SCORECARD.md).

For additional terrain review, use the regular backtester. It reports raw
measurements and mission/safety pass rates, not another composite score:

```bash
python -m backtester.competition_suite --profile long --split holdout
python -m backtester --policy /path/to/policy.pt --suite backtester/examples/long_holdout.json --mode nominal --seed 42 --out results/backtester/<team-or-policy-name>
```

Run the separate visual suite with `--video`; don't mix video settings into
paired numeric comparisons. For uncertainty estimates, use the same
`--mode robustness --trials N --seed 42` arguments for every policy and report
N. A single nominal held-out run is a paired regression check, not a
statistical estimate of hardware reliability.

## One-line team message

Post one compact line in chat with the single aggregate and a few raw metrics.
Put provenance, score components, per-case results and detailed diagnostics in
the zip.

```text
<policy> | score <NN.NN>/100 | safety gate <PASS/FAIL> | best sustained (2 s) <X.XX> m/s | 100 m: nominal <time or DNF>; 5 kg <time or DNF> | signed COT <value>
```

Read the score from `scorecard.json` → `total`; mission/safety outcome and
average speed, tracking RMS and COT values come from `runs.csv` or the ordinary
backtester's `summary.csv`. Include the full `scorecard_version`, policy hash,
and whether the battery was quick or full. Do not report old `suite_score_0_100`
values as current scores; those belong to the retired local composite.

## Zip contents

Keep one top-level folder named after the policy. Include the model, deployment
contract, code needed to reproduce the actor and compact evaluation evidence:

```text
<policy-name>/
  README.md                       # owner, commit/patch, command, known limitations
  policy.pt                       # exact checkpoint evaluated
  deploy.yaml                     # exact observation/action contract used
  agent.yaml                      # architecture/activation configuration, if applicable
  source/                          # changed training/config files or a source patch
  evaluation/
    scorecard.json
    runs.csv
    backtester/                    # optional terrain-review run
      manifest.json
      scenario_suite.json
      metrics.json
      summary.md
      summary.csv
```

If evaluation used a deploy file stored elsewhere, copy that exact file. Include
the full training source when practical; at minimum include a patch plus the
base commit and all changed configuration files. Keep videos separate unless
requested. Exclude virtual environments, caches, full training logs and
credentials such as `hpc_credentials.json`. Never rename or resave the
checkpoint after measuring its SHA256.

The paired terrain comparison tool needs each backtest run's intact
`manifest.json`, `summary.csv` and `cases/*/scenario.json`. Use those unmodified
output folders with `python -m backtester.compare BASELINE CANDIDATE --out
comparison.md`. It reports raw metric deltas and rejects mismatched suites,
seeds, assets, code hashes or scenario coverage.
