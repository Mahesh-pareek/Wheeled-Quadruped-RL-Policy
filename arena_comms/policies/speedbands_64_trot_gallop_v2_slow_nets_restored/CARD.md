# final_trot_gallop_v2

The PR 52 tree with the trot net only in the 2.8-6 m/s band and the PR 52 slow nets put back below 2.8 m/s (the user asked to undo the v1 change that put the trot net in the slow slots). Gallop above 6 m/s as before. Two ramp changes, so it starts and brakes like PR 52:

- **Start ramp above 3 m/s:** the start ramp already in the tree (2.5 m/s^2 up to 3 m/s, 0.5 s hold) now also limits the rise above 3 m/s to 3.5 m/s^2. Before, it passed straight through above 3 m/s; PR 52's gallop nets accelerated at about 3.6 m/s^2 on their own, but the trot net jumps to a raw high command.
- **Brake ramp in the trot band:** while the band speed is above the command, the trot slot now sees the band speed as its forward command (falling at 3 m/s^2, 2 m/s^2 above 6 m/s) instead of the raw command. PR 52's gallop nets braked gently on a raw 0; the trot net stops hard.

The trot net is in the tree once (not four times as in v1), so it is about as fast per step as PR 52's tree plus one Stride-format net.

Our check: built with the tree's `build.py`; actions differ from the earlier trot/gallop build (no ramp changes) by up to 5.93 over 3,072 steps. This is expected where the ramps change the command, but it has not yet been confirmed that the ramps are the only source. Our start/brake test (0 to 3 / 4.5 / 6 / 7 m/s, then 0) on this build is running; numbers will follow.

Correction to the v1 cards: on the organisers' flat floor the wheels have the same grip and rolling resistance as on our training floor (the wheel geoms' own contact settings win). Only the rest of the robot's contact with the floor differs.

sha256 final.pt 7f7f8a4bf28f75e2e2412d9ae2f045477b2ffc5d555ee889bdfd2c49e3caa15c, deploy.yaml f0b74406 (unchanged).
