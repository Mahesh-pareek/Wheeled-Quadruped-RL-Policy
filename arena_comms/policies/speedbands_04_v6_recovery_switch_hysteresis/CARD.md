# v6_switch (candidate: split_gra with pc-a's two fixes and no steady-speed double net)
- Same nets as split_gra (recovery net + gallop in the gallop slot) and rel2dec3's settings. The command split is now a hysteresis switch:
  the gallop is chosen at >= 6.25 m/s and below 4.25 m/s; the recovery net at <= 5.75 m/s and from 4.75 m/s; between the
  thresholds the current choice is kept. A change cross-fades over 0.2 s (the only time both nets run). A brake (newest forward
  command more than 1 m/s below its six-frame maximum) selects the gallop for 1.5 s.
- So: steady 6 m/s runs one net (laptop: same per-step cost as rel2dec3), the 10 cm curb at 4 m/s is on the gallop (pc-b local
  curb test, seed 43: identical to v5, lowest 0.27 m), shoved braking from 6 m/s hands to the gallop.
- policy.pt md5 1357e8bd0259fd95a367e2963edf350d (unpadded; optimize_pi.py applies unchanged).
