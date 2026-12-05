# trot_free_big_br300: bigger-net (1024-512-256) free-wheel locked trot, checkpoint 300, wheel clip 33

Warm start = trot_free_la05 checkpoint 250 widened function-preservingly; same leg anchor (>= 2.8 m/s), plus rolling starts (40 % of
episodes start at 2.0-3.2 m/s with wheels spinning) for the slow-net hand-over; trained to 7 m/s, bench leg motors.
Laptop step test: 3.19 / 3.98 / 4.36 / 4.48 / 4.50 m/s at cmd 3-7, >= 2 wheels in the air ~100 % at cmd 3-7, wheels <= 25 rad/s.
Known: flipped braking from cmd 8.5 (above its training range) when run alone.
