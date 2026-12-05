# trot_robust_999_cmdramp_cap7: free-wheel trot net, robust fine-tune final checkpoint (999), command ramp 1.0 m/s/s, forward command capped at 7, wheel clip 33

Network: 1024-512-256 free-wheel trot net, robust stage: rigid payloads ramped up to 12 kg (CoM +-8.4 cm x/y, z 0.10-0.268 m)
on 60 % of worlds, shoves ramped to 0-300 N every 3-6 s, speed cap 7, top band 4.5-7, 25 % rolling starts. Measured leg-motor curve.
Wrappers inside policy.pt (debug info stripped): forward command capped at 7.0 m/s; forward command rise limited to 1.0 m/s/s.
Laptop tests (bench leg motors, mirrored braking, realistic sensing):
- 54-case slope + push suite (payloads <= 12 kg, shoves <= 300 N): 0 falls, 0 other unsafe cases
- step test cmd 1..7: vx 0.86 / 2.43 / 3.42 / 4.61 / 5.17 / 5.06 / 5.06 m/s, tilt <= 6.6 deg at cmd 5-7, wheels <= 31.7 rad/s,
  clean stop
- constant 7 from standstill: smooth rise, no dip, mean vx 4.45 m/s over 8-18 s
- known: sideways drift at speed. Most of it is the realistic sensor model's constant gyro yaw bias (0.02 rad/s); with that bias
  set to zero the drift of this net family drops from ~35 m to ~2 m on the step test. A standstill gyro-bias calibration helps
  on the robot.
