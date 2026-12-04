# trot_track_100_cmdramp_cap7: free-wheel trot net, speed-tracking fine-tune (checkpoint 100), command ramp 1.0 m/s/s, forward command capped at 7, wheel clip 33

Network: 1024-512-256 free-wheel trot net, fine-tuned from trot_speedpay_350 for speed tracking at 3-5 m/s: fast command band
widened to 3-7.5 m/s (was 5-7.5), adaptive commands both ways (+-1.5 m/s around the current speed, was only same or faster),
forward speed-tracking weight 4.0 (was 2.0). Payloads up to 12 kg on 35 % of worlds and 0-300 N shoves every 4-8 s as before.
Wrappers inside policy.pt (debug info stripped): forward command capped at 7.0 m/s; forward command rise limited to 1.0 m/s/s
(without it the net can lock into rolling at ~2.2 m/s on a 0 -> 7 jump).
Laptop tests (bench leg motors, mirrored braking, realistic sensing):
- step test cmd 1..7 (4 s each): vx 1.22 / 2.17 / 3.18 / 4.48 / 5.37 / 5.70 / 5.68 m/s (trot_speedpay_350: 1.00 / 2.46 / 3.72 /
  5.00 / 5.66 / 5.79 / 5.80), so the overshoot at cmd 3-5 is roughly halved with no loss at 6-7; peak 5.86 m/s under the cap;
  tilt <= 7.7 deg, wheels <= 31.0 rad/s, clean stop
- constant 7 from standstill: smooth rise, no dip, mean vx 5.00 m/s over 8-18 s, pitch <= 5.5 deg
- known: sideways drift at speed as earlier trot nets (~33 m lateral offset by the end of the cmd-7 step); push/payload suite
  not run yet on this checkpoint (trot_speedpay_350: 2 falls / 54)
