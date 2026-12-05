# trot_speedpay_350_cmdramp_cap7: free-wheel trot net, speed + payload fine-tune (checkpoint 350), command ramp 1.0 m/s/s, forward command capped at 7, wheel clip 33

Network: 1024-512-256 free-wheel trot net, fine-tuned from the robust trot stage for speed (forward commands up to 7.5, 40 % of
commands in a 5-7.5 m/s top band, 40 % rolling starts at 2-7 m/s) with rigid payloads up to 12 kg (CoM +-8.4 cm x/y,
z 0.10-0.268 m) on 35 % of worlds and 0-300 N shoves every 4-8 s. Measured leg-motor curve in training.
Wrappers inside policy.pt (debug info stripped):
- forward command capped at 7.0 m/s (a higher command drives as 7)
- forward command rise limited to 1.0 m/s per second (drops pass through). Without it the net locks into rolling at ~2.2 m/s
  when it gets 0 -> 7 at once.
Laptop tests (bench leg motors, mirrored braking, realistic sensing):
- step test cmd 1..7 (4 s each): vx 1.00 / 2.46 / 3.72 / 5.00 / 5.66 / 5.79 / 5.80 m/s, tilt <= 7.4 deg at cmd 7,
  wheels <= 31.3 rad/s, clean stop
- constant 7 from standstill: smooth rise, no dip, trots, mean vx 5.14 m/s over 8-18 s, pitch <= 6.4 deg
- known: sideways drift at speed (~35 m of lateral offset accumulated by the end of the cmd-7 step), as earlier trot nets
- push / payload suite not finished yet; the checkpoint-200 sibling fell in 7 / 54 cases, all hard shoves while moving
  at 3-5 m/s with 5-10 kg, no falls on payload starts
Asks: full protocol blocks as for the earlier builds, especially sideways / turning cases and shoves while trotting.
