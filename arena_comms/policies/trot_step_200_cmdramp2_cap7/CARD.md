# trot_step_200_cmdramp2_cap7: free-wheel trot net with a stepping reward (checkpoint 200), command ramp 2.0 m/s/s, forward command capped at 7, wheel clip 33

Network: 1024-512-256 free-wheel trot net, fine-tuned from trot_track_100 (same recipe: payloads up to 12 kg on 35 % of
worlds, 0-300 N shoves every 4-8 s, forward tracking 4.0, fast band 3-7.5 m/s) plus a stepping reward: feet air time
(weight 5.0, paid for each touchdown after more than 0.05 s in the air) while the command is above 2.8 m/s.
Why: trot_track_100 locks into rolling at about 2.3 m/s when the command jumps 0 -> 7 and needs a 1.0 m/s/s ramp to avoid it.
This net trots out of a sudden command on its own (no ramp: 3.1 m/s at 2 s, 6.0 m/s at 11 s); the ramp here is only to
soften the start pitch (16.5 deg with no ramp, 12.9 deg with this one).
Wrappers inside policy.pt (debug info stripped): forward command capped at 7.0 m/s; forward command rise limited to
2.0 m/s/s (twice as fast as the trot_track_100 build).
policy.pt sha256 a1b55715af3f79a500803a8956ba36008a16709b965853731d297368e83103b0
Laptop tests (bench leg motors, mirrored braking, realistic sensing):
- step test (4 s per step): cmd 2 / 3 / 4 / 5 / 7 -> 2.29 / 3.39 / 4.62 / 5.35 / 5.72 m/s (trot_track_100: 2.17 / 3.18 / 4.48 /
  5.37 / 5.68); peak 5.89; tilt <= 12.0 deg; wheels <= 31.3 rad/s, never above 35
- constant 7 from standstill: 2.0 m/s at 2 s, 4.6 at 5 s, 5.4 at 8 s, 6.0 at 11 s, peak 6.08, then sags to about 5.6 by
  15 s; pitch <= 12.9 deg; clean stop
- known: sideways drift at speed as earlier trot nets (about 31 m lateral offset by the end of the cmd-7 step); push/payload
  suite not run yet on this checkpoint
