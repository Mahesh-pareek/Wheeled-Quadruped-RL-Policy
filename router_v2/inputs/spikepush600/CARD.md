# spikepush600 (arena label it21b__A3_spikepush600_r5): the slow net of router v3
spike600 (`../spike600`) fine-tuned for 600 more iterations with one change: the training pushes go from 1.1 to 1.6 m/s
(`XT_PUSH_XY=1.6`). Training card: ../../training/spikepush600/TRAINING_CARD.md.
Export: iterations/it10_heading/make_submission.py --add_gI 12 --vx 7.0; deploy.yaml identical to spike600's.
TorchScript debug info (*.debug_pkl) stripped; actions identical.
