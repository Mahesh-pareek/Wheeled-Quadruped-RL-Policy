# spike600 (arena label it21b__A2_spike600_r2)
Fine-tune of it21b (it21_b model 1600) with the trunk-spike x front-thigh pairs added to the self-clearance penalty
(XTC_SPIKE=1), 600 iterations, mjlab default physics (implicitfast 5 ms). Training card: ../../training/spike600/TRAINING_CARD.md.
Export: iterations/it10_heading/make_submission.py --add_gI 12 --vx 7.0 (same as it21b; deploy.yaml identical).
TorchScript debug info (*.debug_pkl) stripped; actions identical.
