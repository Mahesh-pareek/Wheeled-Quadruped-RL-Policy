# Test report of the final build

The full v8 Protocol 2 evaluation of `submission/final.pt` (sha256 `140c0efd355157d7…`, build `speedbands_79`), tested at
commit `e798e39f`. The commits after it change documentation and file layout only; `final.pt` is the same file.

- **Suite:** the official protocol v8, Protocol 2 (case list `drivelab_simulator/evaluation/protocol_cases.csv`), in
  simulation only, with the protocol's fixed seeds (the same for every policy).
- **Runs:** 15,985 of 15,986 finished, 0 errors (one sine-wave run hung and was stopped).
- **Headline numbers:**
  - any fall (low body or tipped): 2,017 runs;
  - tipped over: 977 runs (6.1 %);
  - self-collision: 1,440 runs;
  - payloads P0-P15: 662 of 5,312 tipped;
  - pushes of 150-300 N: 105 of 5,312 tipped;
  - motor delay: 77 of 1,660 tipped; sensor delay: 17 of 996 tipped; filtered tilt: 4 of 332 tipped;
  - forward speed reached on flat: a 6 m/s command gives 4.32 m/s, 7 gives 6.06, 8 gives 7.34 and 8.5 gives 7.26.

The report is in [`pr58_speedbands_79_e798e39f_v8p2_06dec/`](pr58_speedbands_79_e798e39f_v8p2_06dec/) (8,981 files,
1.26 GB), copied unchanged from the evaluation, except that one sentence of its text now reads 2,017 runs with any fall
(it said 2,016; the report's own summary line and the run index give 2,017). GitHub shows HTML as source: clone the
repository and open `pr58_speedbands_79_e798e39f_v8p2_06dec/OPEN_THIS_REPORT.html` in a browser.
`metrics_all.json` holds every run's numbers and events.

The report opens with a reading guide; the stress blocks are not expected to pass 100%.
