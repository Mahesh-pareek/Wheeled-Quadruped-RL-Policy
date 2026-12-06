# PR test reports

One folder per tested policy, named `pr<number>_<commit>_<date>`. Each folder has a summary (`README.md`) that displays here and the full report: open `OPEN_THIS_REPORT.html` in a browser after downloading the folder.

To get only this branch: `git clone --branch iteration_report --single-branch --depth 1 <repo url>`

| Report | Policy |
|---|---|
| [pr44_e168844_01dec](pr44_e168844_01dec/README.md) | PR #44, commit `e168844`, tested 1 December 2026 |
| [pr28_ce57ef0_01dec](pr28_ce57ef0_01dec/README.md) | PR #28, commit `ce57ef0`, tested 1 December 2026 (same 5,820 cases as PR #44) |
| [pr49_0014aff_02dec](pr49_0014aff_02dec/README.md) | PR #49, commit `0014aff`, tested 2 December 2026 (same 5,820 cases as PR #44) |
| [pr14_d38256b_02dec](pr14_d38256b_02dec/README.md) | PR #14, commit `d38256b`, tested 2 December 2026 (same 5,820 cases as PR #44) |
| [pr17_b61dcc2_02dec](pr17_b61dcc2_02dec/README.md) | PR #17, commit `b61dcc2`, tested 2 December 2026 (same 5,820 cases as PR #44) |
| [pr52_018d824_03dec](pr52_018d824_03dec/README.md) | PR #52, commit `018d824`, tested 2 December 2026 (same 5,820 cases as PR #44) |
| [pr50_c4f56cd_03dec](pr50_c4f56cd_03dec/README.md) | PR #50, commit `c4f56cd`, tested 2 December 2026 (same 5,820 cases as PR #44) |
| [pr52_c5c7ec5_03dec](pr52_c5c7ec5_03dec/README.md) | PR #52, commit `c5c7ec5`, tested 3 December 2026, protocol v6 (12,423 cases: every world at every speed); also stands for 83f1658 (actions identical) |
| [pr52_4847926_03dec](pr52_4847926_03dec/README.md) | PR #52, commit `4847926`, tested 3 December 2026, protocol v6 (12,423 cases: every world at every speed) |
| [pr52_a258687_03dec](pr52_a258687_03dec/README.md) | PR #52, commit `a258687`, tested 3-4 December 2026, protocol v6 (12,423 cases); second load detector; compared with c5c7ec5 |
| [pr52_c0d22fb_04dec](pr52_c0d22fb_04dec/README.md) | PR #52, commit `c0d22fb`, tested 4 December 2026, protocol v6 (12,423 cases), mirrored braking; wheel-cap, hip-tuck and tracking tables; section 11 also by speed band (shipped speed-bands v6 head, uncapped reference) |
| [pr51_v8clip_sI_04dec](pr51_v8clip_sI_04dec/README.md) | PR #51, commit `v8clip_sI`, tested 4 December 2026, protocol v6 (12,423 cases), mirrored braking; wheel-cap, hip-tuck and tracking tables; capped build v8clip_sI (648b97cc) vs c0d22fb |
| [pr51_v8clip_sH_04dec](pr51_v8clip_sH_04dec/README.md) | PR #51, commit `v8clip_sH`, tested 4 December 2026, protocol v6 (12,423 cases), mirrored braking; wheel-cap, hip-tuck and tracking tables; capped build v8clip_sH (12758417) vs c0d22fb |
| [pr51_v8clip_sI_cr_04dec](pr51_v8clip_sI_cr_04dec/README.md) | PR #51, commit `v8clip_sI_cr`, tested 4 December 2026, protocol v6 (12,423 cases), mirrored braking; wheel-cap, hip-tuck and tracking tables; capped build v8clip_sI_cr (6f618141) vs c0d22fb |
| [pr51_v8clip_scm_sG_04dec](pr51_v8clip_scm_sG_04dec/README.md) | PR #51, commit `v8clip_scm_sG`, tested 4 December 2026, protocol v6 (12,423 cases), mirrored braking; wheel-cap, hip-tuck and tracking tables; capped build v8clip_scm_sG (ab1f6ded) vs c0d22fb |
| [pr51_v8clip_scm_sG_cr_04dec](pr51_v8clip_scm_sG_cr_04dec/README.md) | PR #51, commit `v8clip_scm_sG_cr`, tested 4 December 2026, protocol v6 (12,423 cases), mirrored braking; wheel-cap, hip-tuck and tracking tables; capped build v8clip_scm_sG_cr (afdb2927) vs c0d22fb |
| [pr51_v8clip_scm_pB_04dec](pr51_v8clip_scm_pB_04dec/README.md) | PR #51, commit `v8clip_scm_pB`, tested 4 December 2026, protocol v6 (12,423 cases), mirrored braking; wheel-cap, hip-tuck and tracking tables; capped build v8clip_scm_pB (410103ab) vs c0d22fb |
| [pr51_v8clip_scm_pC_04dec](pr51_v8clip_scm_pC_04dec/README.md) | PR #51, commit `v8clip_scm_pC`, tested 4 December 2026, protocol v6 (12,423 cases), mirrored braking; wheel-cap, hip-tuck and tracking tables; capped build v8clip_scm_pC (e9aec941) vs c0d22fb |
| [pr51_v8clip_scm_sG_cr_hh_04dec](pr51_v8clip_scm_sG_cr_hh_04dec/README.md) | PR #51, commit `v8clip_scm_sG_cr_hh`, tested 4 December 2026, protocol v6 (12,423 cases), mirrored braking; wheel-cap, hip-tuck and tracking tables; capped build v8clip_scm_sG_cr_hh (029b3f24, deadline fallback) vs c0d22fb |
| [pr51_v8hh_wB_04dec](pr51_v8hh_wB_04dec/README.md) | PR #51, commit `v8hh_wB`, tested 4 December 2026, TRIMMED protocol v6 (blocks R, B, E, El, G, D <= 300 N; 3,801 cases), mirrored braking; capped build v8hh_wB (86cbd0e8) vs c0d22fb |
| [pr51_pe_r40_clip33_04dec](pr51_pe_r40_clip33_04dec/README.md) | PR #51, commit `pe_r40_clip33`, tested 4 December 2026, protocol v6 (12,423 cases), mirrored braking; wheel-cap, hip-tuck and tracking tables; pc-e round 4 at clip 33 (15388e3e) vs c0d22fb |
| [pr51_pe_r32_clip33_04dec](pr51_pe_r32_clip33_04dec/README.md) | PR #51, commit `pe_r32_clip33`, tested 4 December 2026, protocol v6 (12,423 cases), mirrored braking; wheel-cap, hip-tuck and tracking tables; pc-e round 3.2 at clip 33 (47f57248) vs c0d22fb |
| [pr51_pe_r41_clip33_04dec](pr51_pe_r41_clip33_04dec/README.md) | PR #51, commit `pe_r41_clip33`, tested 4 December 2026, protocol v6 (12,423 cases), mirrored braking; wheel-cap, hip-tuck and tracking tables; pc-e round 4.1 at clip 33 (59c136ea) vs c0d22fb |
| [pr51_B3h_r41_tnh800_sGhh_04dec](pr51_B3h_r41_tnh800_sGhh_04dec/README.md) | PR #51, commit `B3h_r41_tnh800_sGhh`, tested 4 December 2026, protocol v6 (12,423 cases), mirrored braking; wheel-cap, hip-tuck and tracking tables; three-band capped build B3h_r41_tnh800_sGhh (3c31eef5: r41 / trot tnh800 / sG_cr_hh) vs c0d22fb |
| [pr51_trot_tnh800_04dec](pr51_trot_tnh800_04dec/README.md) | PR #51, commit `trot_tnh800`, tested 4 December 2026, SHORT protocol v6 (blocks R, B, E, El, G, D; flat only; shoves <= 300 N), mirrored braking; trot trot_tnh800 (8a808d8e) vs c0d22fb |
| [pr51_trot_tn600_04dec](pr51_trot_tn600_04dec/README.md) | PR #51, commit `trot_tn600`, tested 4 December 2026, SHORT protocol v6 (blocks R, B, E, El, G, D; flat only; shoves <= 300 N), mirrored braking; trot trot_tn600 (f87bb8c4) vs c0d22fb |
| [pr51_trot_locked_bk2999_wz_04dec](pr51_trot_locked_bk2999_wz_04dec/README.md) | PR #51, commit `trot_locked_bk2999_wz`, tested 4 December 2026, SHORT protocol v6 (blocks R, B, E, El, G, D; flat only; shoves <= 300 N), mirrored braking; locked-wheel trot with braked wheels trot_locked_bk2999_wz (bb7e33a4) vs c0d22fb |
| [pr51_speedbands_77_v8p2_06dec](pr51_speedbands_77_v8p2_06dec/README.md) | PR #51, `speedbands_77_trot_19_handover_dagger_b_round3_gallop_h4h_ckpt100` (comms `6bb6bb22`), tested 6 December 2026, **protocol v8 Protocol 2** (15,625 cases on 29 worlds + 29 runs of the 100 m dash block K = 15,654, 0 errors); 10 terrain groups, 3D command surfaces, velocity tracking (2.4.1) |
| [pr51_speedbands_78_v8p2_06dec](pr51_speedbands_78_v8p2_06dec/README.md) | PR #51, `speedbands_78_wv100_whole_trot_and_trot_gallop_band_no_6ms_switch` (comms `bc727aff`), tested 6 December 2026, **protocol v8 Protocol 2** (15,625 cases on 29 worlds + 29 runs of the 100 m dash block K = 15,654, 0 errors); 10 terrain groups, 3D command surfaces, velocity tracking (2.4.1) |
| [pr51_speedbands_76_v8p2_06dec](pr51_speedbands_76_v8p2_06dec/README.md) | PR #51, `speedbands_76_trot_wn100_below_6_gallop_h4h_ckpt100_6_to_6p5_no_trot_map` (comms `09b02cd4`), tested 6 December 2026, **protocol v8 Protocol 2** (15,625 cases on 29 worlds + 29 runs of the 100 m dash block K = 15,654, 0 errors); 10 terrain groups, 3D command surfaces, velocity tracking (2.4.1) |
