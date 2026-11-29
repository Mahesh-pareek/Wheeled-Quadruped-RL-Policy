#!/bin/bash
# run_parts.sh <batch file> <out root> [parallel 8]
# Batch file lines: <tag> <policy dir> <suite json> <base seed> <sensing: see run_suite.sh> (DATA.tsv lists the batches used).
# Every suite is split into one-scenario parts; part i runs with seed base x 1000 + i, one process each, same setup as
# run_suite.sh. Output: <out root>/<tag>/parts/<i>/cases/*/streams/ep.npz. Everything after round 1's first five
# suites was made this way.
set -u
B=$1 OUT=$2 PAR=${3:-8}; H=$(cd "$(dirname "$0")" && pwd); export BT=${BT:?set BT to an arena/version-1 checkout} H
T=$(mktemp)
python - "$B" "$OUT" > "$T" <<'P'
import json, os, sys
for line in open(sys.argv[1]):
    if not line.strip() or line.startswith("#"): continue
    tag, pol, suite, seed, sens = line.split()
    d = json.load(open(suite)); os.makedirs(f"{sys.argv[2]}/{tag}/parts", exist_ok=True)
    for i, s in enumerate(d["scenarios"]):
        p = f"{sys.argv[2]}/{tag}/parts/{i:03d}.json"; json.dump(dict(d, scenarios=[s]), open(p, "w"))
        print(tag, os.path.abspath(pol), os.path.abspath(p), int(seed) * 1000 + i, sens)
P
xargs -P "$PAR" -L 1 bash -c 'p=$2; bash "$H/run_suite.sh" "$p" "$1" "${p%.json}" "$3" "$4" 1 > /dev/null; echo "$0 $(basename $p)"' < "$T"
rm -f "$T"
