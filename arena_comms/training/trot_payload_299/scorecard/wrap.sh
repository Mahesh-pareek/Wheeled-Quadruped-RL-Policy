#!/bin/bash
# wrap.sh CKPT OUT_DIR [RAMP] [CAP]: raw trot checkpoint (model_N.pt) -> deployable OUT_DIR/{policy.pt,deploy.yaml}
#   = Cap(Slew(TractionPolicy)) with the trot net in the nominal slot (integral gain 8), wheel clip +-33, forward-command
#   rise limit RAMP m/s/s (default 1.0) and forward command cap CAP (default 7.0). Debug info is stripped.
# Needs: CODE = a trot_stepping code tree (for iterations.stride_control.policy), PY = python with torch.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); C=$(readlink -f "$1"); OUT=$(readlink -f -m "$2"); RAMP=${3:-1.0}; CAP=${4:-7.0}
PY=${PY:-python}; CODE=${CODE:?set CODE to the trot_stepping code tree}
rm -rf "$OUT" "$OUT.i" "$OUT.s"; mkdir -p "$OUT" "$OUT.s"
(cd "$HERE/build" && PYTHONPATH="$CODE" $PY build_candidate.py "$OUT.i" --control "$C" | tail -1)
sed -i -E 's/^      - -45\.0$/      - -33.0/; s/^      - 45\.0$/      - 33.0/' "$OUT.i/deploy.yaml"
cp "$OUT.i/deploy.yaml" "$OUT/"
$PY -I "$HERE/mk_cmdslew.py" "$OUT.i/policy.pt" "$OUT.s/policy.pt" "$RAMP" >/dev/null
$PY -I "$HERE/mk_cmdcap.py" "$OUT.s/policy.pt" "$OUT/policy.pt" "$CAP" >/dev/null
rm -rf "$OUT.i" "$OUT.s"; sha256sum "$OUT/policy.pt"
