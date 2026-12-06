# speedbands_79_reset_fix

speedbands_79 rebuilt with one source change: `reset()` now returns every buffer to its freshly loaded value. Cleared on reset:
SpeedBands spf / lgbuf / lg2buf, SlowOrFast smem / sel, GyroCal bias / n / tilt_e, RiseRamp and BrakeRamp hist, and the
`need` flag (back to 1) on SlowNet, FastMixer, FastMixerRetry, SlowOrFast, InputClip and BrakeRamp.
Nothing else differs: same nets, same variant, same deploy.yaml (forward vx 8.5).

- final.pt sha256 456139321560d6f6cc440bbad1e1b328b4f9d930f9cb3481bd9544a99109f18a (supersedes 3e21b1e0, which still left FastMixerRetry need, SlowOrFast sel and two hist buffers)
- First episode after load: actions identical to speedbands_79 (max diff 0).
- After six sweep episodes and reset(): all 82 buffers equal a freshly loaded model's, bit for bit.
- Six-episode sweep with reset between episodes: every episode equals a freshly loaded model (max diff 0);
  the old build differed by 1.8 to 4.1 in episodes 2 to 5.
- `reset_fix.patch`: the source diff (blocks.py).
