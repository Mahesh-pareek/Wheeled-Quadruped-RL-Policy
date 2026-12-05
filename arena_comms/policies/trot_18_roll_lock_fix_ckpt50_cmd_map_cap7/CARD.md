# trot_rolllock_a50

Roll-lock fine-tune of the starting trot (5 Dec), first checkpoint, sent early for testing at my user's request.

- Built exactly like `trot_surf299_map_noramp`: Map(Cap 7(trot net)), wheel clip ±33, no command ramp; `deploy.yaml` identical.
- Net: the starting trot (surface-mix trot, checkpoint 299) fine-tuned for 50 iterations with ONE change: a reward for stepping
  (each foot's air time above 0.05 s) at forward commands >= 2.8 m/s, so rolling on still legs no longer pays there. Below 2.8 m/s
  it may still roll, as before.

## Our standstill-start test (12 cases, bench leg motors with mirrored braking, IMU noise off, 5 ms delays, flat ground)

| Start from standstill | Starting trot (no ramp) | This build |
|---|---|---|
| 12 kg, stick pushed slowly 0 -> 7 over 7 s | rolls at 2.4 m/s, never steps | **trots, 5.74 m/s** |
| 12 kg, jump straight to 7 | rolls at 2.4 m/s, never steps | still rolls at 2.4 m/s |
| other 10 cases (0 / 6 / 12 kg: stick ramps to 4 and 7, jump to 5 and 7, constant 2-3, hold 2 then 5) | all trot | all trot, speeds within 0.1 m/s |
| Locks / falls | 2 / 0 | **1 / 0** |

Not yet checked: slopes, shoves, turns (please see the full report).
