# Candidate-specific actors

## 01 — What is here

- `moving_control.pt`: the earlier fine-tuned nominal control actor carried into the transition research branch; it is not the default speed bands v2 nominal actor.
- `stop_control.pt`: the actor after 300 stop-curriculum PPO updates. It is used by the near-zero stop selector and as the 75% controlled contribution in the robust blend. Each use has independent runtime state.

The remaining 13 shared network exports stay in the repository's existing `policy/nets/` directory.

## Notes

These are runnable exported actors, including their original heading/symmetry wrappers. Hashes are in `../provenance.json`. The stop actor's raw PPO checkpoint is in `../../04_training/`; rebuilding inference does not require rerunning training.
