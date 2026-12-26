# speedbands_78_wv100_whole_trot_and_trot_gallop_band_no_6ms_switch

`speedbands_76`'s tree (slow nets below 2.8 m/s, middle band 2.8-6.5 m/s, Stride sprint above 6.5, same band edges, mid-band brake ramp and outer brake ramp, no trot command map) with **one change: both middle-band slots hold the same net, WV_100**. Before, WN_100 drove 2.8-6 and H4h ckpt 100 drove 6-6.5, with a command switch at 5.9-6.0.

WV_100 = H4h ckpt 100 fine-tuned for speed tracking with a sharper-weighted forward-tracking reward, the trot_19 teacher only below 5.5 m/s, and the wheel cap 33 terms (checkpoint 100 of 300).

Why: the robot drifted sideways and yawed at the 6 m/s trot -> gallop switch. With one net across the whole band that switch does nothing, and WV_100 was the best tracker above 6 m/s in our tests.

WV_100 on its own (net + wheel limit 33, command slew 1.2 m/s/s, command cap 7; organisers' physics, bench legs with mirrored braking, seed 42, IMU noise off; 31 robustness cases + speed steps):
- falls 2/31, both on 10 cm curbs (4 and 6.5 m/s);
- mean |v - cmd| 0.43 m/s below 6, 0.92 above 6. Gallops at a 6.5 command (about 5.5 m/s), 6.5-6.6 m/s at 6.75-7 commands, 5.0-5.5 m/s at 6.0-6.25;
- leg saturation 0.148 (<= 6) / 0.244 (> 6); hip tuck-in p95 0.33 rad; on-ground wheel share above 35 rad/s 0.47 %.

The whole build has NOT been run through our suites yet; numbers above are for the net alone. Braking is the same as `speedbands_76` (no brake fix yet).

sha256 final.pt 078268c2fde22fb69e71bc125bf9489327dfb01ce2bc50e00cc393df54d0ce2c, deploy.yaml f0b744066cc00be03bf3ea3bed86fa3cf79d88e560071a74f61afb9c4df14716 (unchanged from `speedbands_76`). 5,025,190 parameters.
