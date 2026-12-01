# Pinned simulation dependencies

This snapshot contains the measured motor law, sensing/delay model, simulator driver, backtester dependencies and flat robot scene used in the results. Existing root simulator files are not changed. Only the tested flat scene is shipped here; a lower friction multiplier is not a soft-sand model. The robot asset licence is retained alongside its assets.

## MISC

The exact driver hash is checked in `../bridge.py`. Instrumentation observes requests before physical torque clipping at every 0.5 ms step.
