# blend: r51 tree + pc-b's trot_surf299_map_r1.2, sprint from 6.0 (back below 5.5)

Three copies run every step (`trot_blend_loop/loop/blend.py`, comms `43fa9203e`, tools `arena_comms/tools/trot_blend/`):
- **below 3.3 m/s (back below 3.0):** r51 = `round4_1_with_all_four_nets_handover_trained_sprint_from_6p25_no_speed_cap` (`6b55a021…`, PR #56's final.pt)
- **3.3 to the sprint switch:** pc-b's `trot_surf299_map_r1.2` (`8fa803ed…`, comms `c66df7b`), unchanged, on the raw command
- **from 6.0 (back below 5.5):** the same r51 tree (its fast branch)

Bands follow the forward command ramped at 1.0 m/s/s; 0.4 s cross-fade; the fast band keeps control while the wheel rim is
above 3.5 m/s. `deploy.yaml` is r51's (identical to pc-b's).

Results (PR #51 comment 7436621394): 11 cases on `zz_view_roll.xml`, card.sh settings, no falls.
- sudden 0 -> 7: 5.99 m/s at command 7, dip 0.89; ramp 3 -> 7 -> 0: 6.44, dip 0.70
- 9 turn cases (3 / 5 / 6.5 m/s x 0.5 / 1.0 rad/s, 12 kg at 1.0): no falls; at 1.0 rad/s it slows to 3.0-3.5 m/s and turns at about 0.4 rad/s
