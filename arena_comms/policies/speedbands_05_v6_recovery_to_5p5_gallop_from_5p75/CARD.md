# v6_switch2 (v6_switch + pc-a's two fixes)
- As v6_switch, with two changes to the gallop-slot switch:
  1. the recovery net's band ends lower: recovery at <= 5.5 m/s, gallop at >= 5.75 m/s (hysteresis between), so a steady 6 m/s
     cruise is always the gallop;
  2. a brake (newest forward command more than 1 m/s below its six-frame maximum) switches to the gallop at once, no cross-fade.
- Unchanged: gallop below 4.25 m/s (recovery again from 4.75), 0.2 s cross-fade on other changes, rel2dec3's settings.
- policy.pt md5 e51507d1a0b365e1d4b903763ae46c13 (unpadded; optimize_pi.py applies unchanged).
