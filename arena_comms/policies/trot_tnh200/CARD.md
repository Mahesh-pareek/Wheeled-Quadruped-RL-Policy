# trot_tnh200: free-wheel trot candidate for the mid band (4 Dec), checkpoint 200 of a running fine-tune

Stride control net from the measured-motor locked-then-free trot run (free stage, model 2999), fine-tuned under the
wheel cap (target clip +-33, shoulder penalty from 32, over-limit penalty above 34, commands to 6 m/s) with a hip band
(hip side joints free within +-5 deg, quadratic beyond). Built as a Stride candidate: this net drives below 7 m/s,
Stride v3's robust expert above. deploy.yaml wheel clip +-33.

Viewer (bench motors, realistic sensing, steps 1 -> 7.7 m/s): 3.35 / 4.24 / 4.79 / 5.23 / 5.33 m/s at cmd 3-7,
wheels <= 35 rad/s through cmd 6 (1.6 % at cmd 7), hip tuck 0.07-0.11 rad, no falls; veers right ~32 m by cmd 7.
