# kit_tests: teammate test kits, gate probe and gate fix

Code used on 16 Nov 2026 to:

1. test K / RMA / IDH / BOTH / shipped PR #14 on the teammates' test kits;
2. find why the re-runs are slower than PR #14;
3. re-teach the traction gate on IDH's own gait.

Everything here is **evaluation plus a small classifier retrain**; no PPO training. These are copies of the files that ran on the cluster.

## What's in this folder

| File | What it does |
|---|---|
| `scripts/kit_run.py` | Runs the teammates' kits on one policy. Gives each policy its own copy of the kit, so outputs never mix. Parts: `dash` (DriveLab 100 m grass dash with video, 18 runs), `gauntlet` (184 stress configs + 3 presets with video), `envsuite` (quick + full ×2 seeds), `ladders` (optional, slow) |
| `scripts/dash_wrap.py` | Runs the kit's `drivelab_grass_dash.py` unchanged. Only the HUD font path changes: it falls back to matplotlib's DejaVu font when Ubuntu's isn't there |
| `scripts/selfcol.py` | Stand-in for DriveLab's old `selfcol.py`, which `drivelab_grass_dash.py` imports but `drivelab.zip` no longer ships. Same rule as DriveLab's `events.py`: any robot–robot contact counts, and an event ends after 0.1 s without contact. Also records the peak contact force |
| `scripts/kit_compare.py` | Gathers the downloaded kit results into side-by-side tables (`kit_summary.json`) |
| `scripts/speed_probe.py` | **Gate probe.** Builds a policy in memory from PR #14's package with chosen driver slots and gate changes, then drives it at 8 / 8.5 m/s on the organisers' flat floor (DriveLab's copy of the organisers' rollout). It records the gate's internal state every 20 ms, which shows which driver is actually steering |
| `scripts/gate_fix.py` | **Gate fix.** Records a run's drivers on PR #14's traction tracks, then adds those drives to PR #14's classifier dataset. Retrains the classifiers with PR #14's own `augment_traction.py` / `train_traction.py`, builds `<V>_newgate`, and runs the team dashes and the 14-track safety check |
| `scripts/*.pbs` | PBS job files for the cluster. `kit_job.pbs` uses a GPU (needed for the dash videos); `kit_job_cpu.pbs` is CPU-only (gauntlet + envsuite) |
| `scripts/skip_parts.json` | Tells `kit_run.py` to skip the gauntlet and envsuite parts, which separate CPU jobs ran. **Delete it or empty it to `{}`** before using `kit_run.py` for every part in one job |
| `../submission/` | **IDH_newgate_v2, the submitted policy: IDH with the retrained gate (round 2, recorded at 7.5/8/8.5/9 m/s).** Full deployable package: `final.pt`, `final_weights.pt`, `deploy.yaml`, `agent.yaml`, `MODEL_CARD.md`, and the four driver packages in `slots/F_*` |
| `policies/gates/IDH_v2/` | The retrained classifier ensemble (`gate.pt`), its `training.json` (accuracy, false-safe counts) and the exact dataset it was trained on (`dataset.npz`) |
| `../lineage/stride_rmaid_IDH/` | Training record of the IDH drivers: each chain step's handed-on checkpoint, `params/` and triage log |

Test videos and the kit result summary are in `../kit_test_videos/`.

## Layout it expects (on the cluster)

The scripts run inside the team container through our checkout's `scripts/stride_rmaid/run.sh`. That script mounts only the run folder, so everything lives inside it:

```
<run folder>/                      e.g. <run folder>
  scripts/stride_rmaid/run.sh      container wrapper (from stride_rmaid.zip)
  lineage/stride_control_v3/submission/   shipped PR #14 package (base for every composition)
  analysis/rmaid/<V>/final/        K, RMA, IDH, BOTH final policies
  analysis/rmaid/<V>/slots/F_*     their driver packages (used by the probe / gate fix)
  lineage/stride_control_v3/classifier/dataset.npz   PR #14's gate dataset (34 MB, in this repo)
  kit_tests/
    base/        grass_env.zip -> xterra_gauntlet/ contents, without its runs/ folder
    drivelab/    drivelab.zip -> drivelab/ contents, plus scripts/selfcol.py
    kit_run.py dash_wrap.py speed_probe.py gate_fix.py *.pbs     (from scripts/ here)
```

## How to run (team rules: through `qsub`, debug-queue smoke test first)

Every job needs `ITER` (the run folder) and `XT_BUNDLE` (the container bundle, `<container bundle path>`).

```bash
cd <run folder>
V="ITER=$PWD,XT_BUNDLE=<container bundle path>"

# 1. smoke test of the kits (one short run of each harness, ~3 min)
qsub -P <project> -q debug -l walltime=00:29:00 -N kit-smoke -j oe -o run/pbs_logs/kit_smoke.out \
     -v $V,LABEL=K,POLICY=analysis/rmaid/K/final/final.pt,SMOKE=1 kit_tests/kit_job.pbs

# 2. full kits on one policy (about 30 min; LABEL names the output folder kit_tests/kit_<LABEL>)
qsub -P <project> -q standard -l walltime=06:00:00 -N kit-IDHng -j oe -o run/pbs_logs/kit_IDHng.out \
     -v $V,LABEL=IDHng,POLICY=submission/final.pt,PARTS=dash:gauntlet:envsuite \
     kit_tests/kit_job.pbs

# 3. gate probe (about 1 min): which driver steers, tick by tick
qsub -P <project> -q debug -l walltime=00:20:00 -N probe -j oe -o run/pbs_logs/probe.out \
     -v $V,ARGS="--out analysis/rmaid/speed_probe --only PR14 K IDH --cmds 8.0 8.5 --workers 6" kit_tests/probe_job.pbs

# 4. gate fix (about 10-20 min), e.g. round 2 for IDH
qsub -P <project> -q standard -l walltime=03:00:00 -N gatefix -j oe -o run/pbs_logs/gatefix.out \
     -v $V,ARGS="--variants IDH --tag _v2 --record-cmds 7.5 8.0 8.5 9.0 --stages open record train build team safety" \
     kit_tests/gatefix_job.pbs
```

Every part skips work that already finished, so a job can be resubmitted after a failure.

## Outputs

| From | Where |
|---|---|
| kits | `kit_tests/kit_<LABEL>/runs/drivelab_grass/*/` (`summary.json`, `video.mp4`), `kit_tests/kit_<LABEL>/runs/ledger.jsonl` (gauntlet), `kit_tests/kit_<LABEL>/analysis/envsuite/{quick,full_s2}/runs.csv` |
| probe | `analysis/rmaid/speed_probe/<variant>/{summary,ticks}_v<cmd>.*` and `summary.json` |
| gate fix | `analysis/rmaid/gatefix/{record,datasets,gates,policies,team,safety}/` and `safety_summary<tag>.json` |

## Results so far (16 Nov)

- **Why the re-runs are slower:** PR #14's gate classifiers never trust a re-trained robust driver's gait, so the sprint driver steers 0 % of the dash (PR #14: 97 %). K's sprint driver is also slow on its own; IDH's is not.
- **IDH_newgate_v2 in the team test:**
  - 7.5 m/s: 15.0 s;
  - **8.0 m/s: 14.13–14.24 s** (PR #14's average is 14.44 s);
  - 8.5 m/s: 16.8–17.6 s.
  - 9/9 passed, no collisions.
  - All 14 holdout traction tracks pass, and on slippery ground it is held back just like PR #14.
- **Still open:**
  - At 8.5 m/s, IDH's sprint driver tilts up to 23.6° and trips the gate's wobble guard (limit about 23.6°), so recovery takes over for 3 s.
  - The kits have not yet been run on `IDH_newgate_v2`.
- None of this matters at commands of 7 m/s or below: the gate never uses the sprint driver there.
