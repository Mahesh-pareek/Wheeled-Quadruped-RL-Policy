# v6_switch2_d60 (v6_switch2 + split band deceleration)
- As v6_switch2 (the shipped speed-bands v6), but the gallop band's speed falls at 2 m/s^2 above 6.0 m/s (version 5's rate) and at 3 m/s^2 below.
- Why: the team protocol's payload block (10 kg mounted 14 cm up, offset +-7 cm) falls during brakes from 8.5 m/s:
  v5 8 / v6_switch2 14 / this 6 of 36 (PR 50 0), 54 cases on the bench curve; 4 m/s cases unchanged (8-9 of 18).
- policy.pt md5 in the commit message / pc-b comment.
