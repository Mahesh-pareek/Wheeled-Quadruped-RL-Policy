# 03: wide net, rolling starts

- **Start:** warm from 02 `model_250_widened_1024x512x256`. 1500 iterations.
- **Knobs:** stage 02's set, plus:
  ```
  STRIDE_HIDDEN=1024x512x256 STRIDE_ANCHOR=0.5 STRIDE_ANCHOR_WHEEL=0 STRIDE_ANCHOR_VMIN=2.8
  STRIDE_ROLL_FRAC=0.4 STRIDE_ROLL_V=2.0:3.2
  ```
  - The anchor teacher is the widened stage-02 net.
  - `STRIDE_ROLL_FRAC` / `STRIDE_ROLL_V`: 40 % of resets start rolling at 2-3.2 m/s (`iterations/stride_control/rolling_start.py`).
- **Checkpoint:** `model_1499`, sha256 `42b46933…`. It is the warm start of stage 04.
- **Result:**
  - 3.63 / 4.44 / 4.91 / 5.24 / 5.30 m/s at commands 3-7, and 6.10 at 8.5;
  - wheels <= 33 rad/s;
  - front wheels 9-11 cm ahead of the CoM at commands 4-7.
- **Code:** `../../code/`, with this stage's own versions of the files it changed in `changed_code/`.
