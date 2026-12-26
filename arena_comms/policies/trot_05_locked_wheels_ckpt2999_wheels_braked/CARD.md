# trot_locked_bk2999_wz: trot_locked_bk2999 with every wheel velocity target set to 0 (braked wheels), wheel clip 33

Leg actions are identical to trot_locked_bk2999 (max diff 0); only the four wheel outputs are replaced by 0, so the wheel PD
holds the wheels still, the closest the normal deploy layout gets to the locked-wheel training.
Realistic back-tester, bench legs: steady 3.36 / 4.13 / 4.43 m/s at cmd 3 / 4 / 5. Hand-over from a rolling slow net into it
nose-dived (wheels stop abruptly); it is meant to be tested standalone, from rest.
