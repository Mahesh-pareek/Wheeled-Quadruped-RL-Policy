# trot_locked_bk2999: locked-wheel trot (Stride stack, bench leg motors), checkpoint 2999, raw net, wheel clip 33

Trained with the wheels locked: wheel armature 20 in training only, so the net never learned to use its wheel outputs.
The deploy layout cannot lock wheels. To see the trained gait, run it with a locked / high-armature wheel (wheel armature 20)
if your simulator allows it. On a normal free wheel the net spins its wheels and falls.
Locked-wheel viewer: trots, holds about 4.75 m/s at cmd 5 on bench leg motors.
Deployable variant: trot_locked_bk2999_wz (same legs, wheel targets 0).
