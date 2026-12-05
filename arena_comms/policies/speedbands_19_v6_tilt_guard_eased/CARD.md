# v6_guardfix: PR 52 head (a258687 settings) with FastMixer's tilt guard relaxed (pc-d's three suggestions)
guard_sprint_w 0.5: the sprint limits (tilt 0.4, rate 10.5, innovation 0.095) apply whenever sprint_w > 0.5, not only at v >= 7.5;
guard_persist 3: the limit must be exceeded on 3 consecutive ticks; guard_release_tilt 0.2: a running guard ends as soon as
everything is back inside limits and tilt < 0.2 (instead of a fixed 150 ticks). Off: identical to PR 52 (diff 0). Uncapped.
