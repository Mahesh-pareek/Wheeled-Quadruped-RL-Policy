# 02: free wheels, legs anchored to the locked-stage trot

- **Start:** warm from 01 `model_2999`, `gate_stage.sh ft` (wheels free).
- **Knobs:**
  ```
  STRIDE_ANCHOR=0.5 STRIDE_ANCHOR_WHEEL=0 STRIDE_ANCHOR_VMIN=2.8
  XTWC_TARGET=33 XTWC_START=31 XTWC_MAX=33 XTWC_W=-3 XTWC_W2=-20 STRIDE_SPEED_CAP=7
  ```
  - The `STRIDE_ANCHOR_*` knobs hold the legs to the warm-start net, legs only, at forward commands >= 2.8 m/s.
  - The `XTWC_*` knobs are the wheel-speed cap terms.
  - The remaining knobs follow stage 01's free-stage set: ACS, heading 20 s, gap / hip / hip-acc / hip-vel / heading / vy as in 01, bench motor, TRQ90 -1.
- **Checkpoints:**
  - `model_250`.
  - `model_250_widened_1024x512x256`: the same net widened with `scripts/stride_control/widen.py` (Net2Wider, jitter 1e-3, exported action difference 6e-4). It is the warm start of stage 03.
- **Result:** free-wheel trot, 4.34 / 4.69 m/s at commands 5 / 6, with wheels around 20 rad/s (the legs do the work).
- **Code:** `../../code/`, with this stage's own versions of the files it changed in `changed_code/`.
