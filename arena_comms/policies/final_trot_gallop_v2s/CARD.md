# final_trot_gallop_v2s

`final_trot_gallop_v2` (PR 52 slow nets below 2.8 m/s, trot 2.8-6, gallop-trot net 6-6.5, PR 52 gallop/sprint path above, start and brake ramps) plus a **staged hand-up** for when the robot does not reach the commanded speed:

- **Trigger (commands 3.5-6 m/s):** the wheel-speed estimate (wheel joint velocities x 0.086 m, low-passed over 0.5 s) stays more than 0.8 m/s under the command for 1.5 s, or the PR 52 heavy-load detector flags.
- **Stage 1:** the gallop-trot net (6-6.5 m/s slot) drives for 1 s.
- **Stage 2:** if it is still short of the command, control goes to the PR 52 gallop/sprint path (FastMixer) with the usual 0.2 s cross-fade. If stage 1 reaches the command, it stays on stage 1.
- **Commands 6-6.5 m/s:** always stage 1 for 1 s, then straight to the gallop/sprint path.
- Released when the command moves by more than 0.5 m/s, drops below 3.5 m/s, reverses, a pose command, or reset.

Why: under 6-12 kg v2 fell short above 6 m/s (7 m/s command, 6 kg: 5.41 vs PR 52 6.12), and in the hand-over lock the trot rolls at about 2.4 m/s under a 4-5 m/s command. The PR 52 load detector alone flags only 2 of 8 loaded runs (exact replay of our load test), so the hand-up does not wait for it.

Our check: built with the tree's `build.py`; actions differ from v2 by up to 5.57 over the standard 3,072-step check (that sequence includes 6-6.5 m/s commands, where the driver always changes). Our load test (3-7 m/s x 0/6/12 kg) and both 12-case roll-lock suites on this build are running; numbers will follow.

sha256 final.pt 56db36a3bb4e0df68f47984a79600834d372ecf66910e86eab7ca195090ff757, deploy.yaml f0b74406 (unchanged).
