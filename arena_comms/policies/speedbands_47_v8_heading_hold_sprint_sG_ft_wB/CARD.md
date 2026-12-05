# v8hh_wB: clip V8 tree (variant v8_clip_scm_hh: wheel_vmax 34 + final clip, bands hi_up 4.0 / hi_dn 3.6, sprint from 4.0, slow-command cap 2.6, HeadHold to 7.25) with sprint net = sG fine-tune wB.
wB recipe: sG warm start; over-command penalty (fixes overshoot, no remap needed); fast band from 4.0; payloads up to 10 kg (half of episodes); mixed surfaces; 150-300 N shoves; bench motors with mirrored braking.
Screen (2 seeds, realistic rolling floor, mirrored braking) vs v8clip_scm_sG_cr_hh / pr52:
- falls 0/12 (both 0/12)
- cmd 5: 5.48/5.62 (5.12/5.08; 5.31/5.27); cmd 7: 7.13/7.19 (6.90/7.31; 6.22/6.31); cmd 8.5: 7.42/6.83 (7.52/6.44; 8.52/8.29); ramp at 8: 7.60/7.46 (7.65/6.50; 7.47/7.82)
- 10 kg brake from 6: 14/13 deg; from 8.5: 14/12 deg (sG_cr_hh 13/14)
- leg share over the bench curve: thigh 4.5 %, knee 13.0 % (sG_cr_hh 5.5 / 12.1; pr52 4.6 / 7.5)
- wheel on-ground share > 35 rad/s: 1.4 % pooled, 2.2 % worst wheel (sG_cr_hh 1.5 / 1.9; pr52 24.3 / 27.0)
