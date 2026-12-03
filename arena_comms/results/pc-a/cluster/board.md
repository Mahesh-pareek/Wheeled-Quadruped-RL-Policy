# pc-a cluster run: v5 vs rel2dec3 vs split_gra, seeds 42-44

One cluster node type, bench leg curve, stress mode, L1 j0/r4/r8/r4e/r8e + L0a + L0b300 (all <= 300 N), 712 runs per policy per seed.

| policy | suite | runs | falls | self-coll cases | unsafe | mission | progress | vx mean | best 2 s | max tilt | tilt ≥17° runs | min height (runs <0.3 m) | vx settled ≤0.5/≤0.8/fail (mean abs) | over-limit runs (fell/unsafe) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **v5** | **TOTAL** | 712 | **9** | **3** | 12 | | 0.79 | | | | **136** | **(14)** | | |
| **v5@s43** | **TOTAL** | 712 | **8** | **1** | 9 | | 0.79 | | | | **141** | **(11)** | | |
| **v5@s44** | **TOTAL** | 712 | **8** | **0** | 8 | | 0.79 | | | | **142** | **(15)** | | |
| **rel2dec3** | **TOTAL** | 712 | **8** | **3** | 11 | | 0.79 | | | | **136** | **(14)** | | |
| **rel2dec3@s43** | **TOTAL** | 712 | **8** | **1** | 9 | | 0.79 | | | | **142** | **(11)** | | |
| **rel2dec3@s44** | **TOTAL** | 712 | **8** | **0** | 8 | | 0.79 | | | | **143** | **(15)** | | |
| **split_gra** | **TOTAL** | 712 | **10** | **2** | 12 | | 0.77 | | | | **134** | **(18)** | | |
| **split_gra@s43** | **TOTAL** | 712 | **9** | **1** | 10 | | 0.77 | | | | **131** | **(17)** | | |
| **split_gra@s44** | **TOTAL** | 712 | **9** | **1** | 10 | | 0.77 | | | | **135** | **(13)** | | |
| policy | 0-1 m/s | 1-3 m/s | 3-4 m/s | 4-5 m/s | 5-6 m/s | 6-7 m/s | 7-8 m/s | 8-max m/s |
|---|---|---|---|---|---|---|---|---|
cells: falls/unsafe of runs, binned by the run's base cmd_vx
