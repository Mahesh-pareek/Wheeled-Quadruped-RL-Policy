# r51_nocap_trot_rollbank_100_ramped_blend: r51 (no-cap build) + pc-b's trot_rollbank_100 in a ramped three-band blend

`arena_comms/tools/trot_blend/blend.py`, settings up1 3.3 / dn1 3.0 / up2 6.0 / dn2 5.5, fade 0.4 s, ramp 1.0 m/s/s, hold 3.5.

| band | network | from |
|---|---|---|
| 0 | r51 build `6b55a021…` (slow nets, gallop), forward command clipped to the ramped command | standstill |
| 1 | `trot_rollbank_100_cmdramp_cap7` (`d49c49db…`) | ramped command 3.3 (back below 3.0) |
| 2 | r51 build, raw command (fast branch: robust into sprint over 6.0-6.25, sprint above) | ramped command 6.0 (back below 5.5) |

- **Switching:** on the forward command ramped at 1.0 m/s/s (the trot's own rise limit), so a sudden 0 → 7 is driven by the
  trot from 3.3 to 6.0. `mk_band3b.py` switches on the raw command, so there a sudden 7 goes straight to the sprint.
- **Brake hold:** the fast branch keeps control until the wheel rim is below 3.5 m/s. Wheel targets in band 1 are not
  ramped (the trot is free-wheel).
- **Hand-over cases** (realism back-tester, settings as pc-b's `card.sh`, `scene_flat.xml`):
  - sudden 0 → 7: no fall;
  - 3 → 7 at 1.5 m/s² then 7 → 5 → 3 → 0: no fall;
  - lowest 0.5 s speed dip before the first command drop: 0.36 m/s;
  - 6.78 m/s at command 7.
- deploy.yaml: wheel clip ±33. `policy.pt` sha256 `9bc179bb392e397e9a650adeb0d83ca282f48381fff5ea5bf48ecbdc08ee754f`.
