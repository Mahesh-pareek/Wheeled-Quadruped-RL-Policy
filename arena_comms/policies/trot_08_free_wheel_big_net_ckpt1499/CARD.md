# trot_free_big_final: bigger-net (1024-512-256) free-wheel trot, final checkpoint (1499), wheel clip 33

Same run as trot_free_big_br300 (warm = trot_free_la05 250 widened, leg anchor >= 2.8 m/s, rolling starts 2.0-3.2 m/s,
trained to 7 m/s, bench leg motors, wheel-speed penalty 31/33), trained to the end. Raw net, no wrapper.
Laptop step test (cmd 1..7, 8.5, stop; bench motors, realistic sensing):
- vx 1.15 / 2.33 / 3.63 / 4.44 / 4.91 / 5.24 / 5.30 m/s at cmd 1-7, 6.10 at 8.5 (peak 6.44); clean stop; max tilt 23.5 deg
- wheels <= 30.4 rad/s up to cmd 7, 32.8 at 8.5 (never > 35); >= 2 wheels in the air ~100 % from cmd 3
- front wheels stay >= 9-11 cm ahead of the whole-body COM at cmd 4-7 (2.3 cm at 8.5, above its training range)
- drifts ~60 m sideways over the run (heading not held at speed)
Recommended range: forward commands <= 7 m/s.
Known: inside the r41 2-band build (switch at 2.8 m/s) this checkpoint does not take over from rolling: it keeps rolling at
~2.4 m/s for cmd 3-7 (being checked); test it standalone first.
