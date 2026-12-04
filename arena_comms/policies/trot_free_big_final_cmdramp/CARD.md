# trot_free_big_final_cmdramp: trot_free_big_final + forward-command rise limiter (1.0 m/s per second), wheel clip 33

Same network as trot_free_big_final, wrapped with a limiter on the forward command it sees: the command can rise by at most
1.0 m/s per second (decreases pass through at once). Why: the raw net locks into rolling (~2.4 m/s, wheels ~30 rad/s, no
stepping) when it gets a big command jump from standstill (e.g. 0 -> 7); with a gradual rise it trots.
Laptop tests (bench leg motors, realistic sensing):
- constant 7 from standstill: trots from ~6 s, vx 5.4 / 5.8 / 5.9 m/s at 8-10 / 10-12 / 12-16 s (raw net: rolls at 2.36)
- step test cmd 1..7, 8.5, stop: same as the raw net (5.29 at cmd 7, 6.15 at 8.5, peak 6.44); wheels <= 32.4 rad/s
  except one 39 rad/s spike during the 8.5 -> 4.25 drop; clean stop
- stop from 7: pitch up to ~22 deg in one run (12 deg with a 0.7 m/s/s limiter), stays upright
Costs: reaching 7 from rest takes ~7 s. Recommended range: forward commands <= 7 m/s.
