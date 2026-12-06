# speedbands_79_reset_fix

speedbands_79 rebuilt with one source change: `reset()` returns every stateful buffer to its freshly loaded value.
Cleared on reset (in addition to what was already cleared): SpeedBands s / sel / w / turn / ti / tcnt / dnv / spf / lgbuf / lg2buf,
SlowOrFast smem / sel, GyroCal bias / n / tilt_e, RiseRamp and BrakeRamp hist, and the `need` flag (back to 1) on SlowNet,
FastMixer, FastMixerRetry, SlowOrFast, InputClip and BrakeRamp. Same nets, variant and deploy.yaml (forward vx 8.5).

- final.pt sha256 01603fae909e213f2b6cfda5bcf926cd76be5b799f7261e52851ea8a9b17a6fc (supersedes 45613932 and 3e21b1e0)
- First episode after load: actions identical to speedbands_79 (max diff 0).
- `reset_check.py`: eight 300-step episodes ending in different states (mid-sprint at 8 m/s, turning at 5, yaw in place, braking,
  pose, repeated shoves, reverse, sideways); after each, reset() leaves all buffers bit-identical to a freshly loaded model's.
  On 45613932 it still finds SpeedBands s / turn / ti / tcnt.
- Six-episode sweep with reset between episodes: every episode's actions equal a freshly loaded model's (max diff 0).
- `reset_fix.patch`: the source diff (blocks.py).
