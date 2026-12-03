# v6_loadgate2: v6_loadgate + the outer (slow) policy also follows the band ramp while a load is flagged

In v6_loadgate the gallop brakes along the 2 m/s² band ramp, but below band speed 2.8 m/s the outer policy takes over and
still sees the raw 0 command (hard stop). Offset 10 kg loads fell about 1 s after that hand-back. Here the outer policy's
six command frames are max(band ramp, raw) while flagged. Unflagged: identical to v6_loadgate (and to shipped v6).
