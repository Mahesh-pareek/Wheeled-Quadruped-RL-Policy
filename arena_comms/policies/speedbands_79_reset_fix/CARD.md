# speedbands_79_reset_fix

speedbands_79 rebuilt with one source change: `reset()` now clears every buffer that used to carry state across episodes
(SpeedBands spf / lgbuf / lg2buf, SlowOrFast smem, GyroCal bias / n / tilt_e, FastMixer and SlowNet `need` back to 1).
Nothing else differs: same nets, same variant, same deploy.yaml (forward vx 8.5).

- final.pt sha256 3e21b1e04fc067a92713bafe298223aced982586aa1d96852736c6d3b6274c9d
- First episode after load: actions identical to speedbands_79 (max diff 0).
- Six-episode sweep with reset between episodes: every episode equals a freshly loaded model (max diff 0);
  the old build differed by 1.8 to 4.1 in episodes 2 to 5.
- `reset_fix.patch`: the source diff (blocks.py).
