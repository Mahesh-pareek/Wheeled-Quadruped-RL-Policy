# trot_surf299_map_noramp

The starting trot build `trot_surf299_map_r1.2` with the forward-command ramp removed (user request, 5 Dec).

- Built as Map(Cap 7(trot net)), wheel clip ±33. The trot net is the surface-mix trot fine-tune, checkpoint 299.
- **Command map** (below 6 m/s only): a stick command of 1 / 2 / 3 / 4 / 5 m/s reaches the net as 0.79 / 1.66 / 2.48 / 3.26 / 4.1, so the actual speed matches the stick. Identity from 6 up; reverse commands pass through.
- **Cap:** forward commands above 7 m/s are capped at 7.
- **No ramp:** the net sees stick changes at once. (The old build limited the rise to 1.2 m/s per second.)
- `deploy.yaml` is identical to `trot_surf299_map_r1.2`'s.

## Our checks (bench leg motors with mirrored braking, IMU noise off, 5 ms action delays)

Start from standstill, 13 s per case:

| Command | Mean speed (no ramp) | Mean speed (ramp 1.2) | Gait (no ramp) |
|---|---|---|---|
| 2.5 | 2.22 | 2.09 | trot (24 % rolling) |
| 3 | 2.62 | 2.45 | trot |
| 4 | 3.46 | 3.21 | trot |
| 5 | 4.04 | 3.72 | trot |
| 6 | 4.85 | 4.38 | trot |
| hold 3, then 6 | 4.33 | 4.02 | trot |

No falls, no rolling lock in these cases. Worst leg-motor saturation 0.145 (at command 6).

**Known weakness:** a sudden jump from 0 straight to 6.5 or 7 **with a 12 kg payload** stays rolling at about 2.4 m/s and never starts stepping. The ramped build trots in that case (4.7 m/s). Without payload the same jump trots at 5.4 m/s.
