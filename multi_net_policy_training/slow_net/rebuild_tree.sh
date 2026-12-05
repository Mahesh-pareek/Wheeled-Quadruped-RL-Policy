#!/bin/bash
# Rebuild the exact training tree of one model: the repo root's files, with the model's code_overrides/ on top.
#
#   bash slow_net/rebuild_tree.sh <03_wheels_heading_sprint_chain|04_spike_thigh_clearance|05_pushes_1p6_exported_slow_calm> <out_dir>
#   (the old run names it21b / spike600 / spikepush600 also work)
#
# TREE.sha256 lists every file of the tree the model was trained with (code, robot model, meshes), as copied from its
# training folder with only comments, names and machine paths cleaned, minus the development check and evaluation
# scripts under iterations/ that the training run never imports (iterations/README.md lists them). Files equal to the repo root are taken from
# the root; the rest are in code_overrides/. Copies stored once are found through the repo root's COPIES.tsv, near-copies
# (stored as a patch) through its NEAR_COPIES.tsv. The last step checks every file against TREE.sha256, so a later edit of
# the root code shows up as a FAILED line instead of silently changing the rebuilt tree.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); root=$(cd "$here/.." && pwd); top=$(cd "$root/.." && pwd)
m=$1 out=$2
case "$m" in it21b|03_wheels_chain_end) m=03_wheels_heading_sprint_chain ;; spike600) m=04_spike_thigh_clearance ;; spikepush600|05_stronger_pushes) m=05_pushes_1p6_exported_slow_calm ;; esac
d=$here/$m
[ -f "$d/TREE.sha256" ] || { echo "unknown model $m"; exit 1; }
# copies stored once (repo root COPIES.tsv): a listed path is read from the kept file it equals
declare -A kept
while IFS=$'\t' read -r sha copy k; do case "$sha" in '#'*|'') ;; *) kept[$copy]=$k ;; esac; done < "$top/COPIES.tsv"
at() { local p=${1#"$top"/}; [ -f "$1" ] && echo "$1" || { [ -n "${kept[$p]:-}" ] && echo "$top/${kept[$p]}"; } || true; }
# near-copies (repo root NEAR_COPIES.tsv): a listed path is rebuilt from its base file and patch
declare -A nbase npatch
while IFS=$'\t' read -r sha copy b pf _; do case "$sha" in '#'*|'') ;; *) nbase[$copy]=$b; npatch[$copy]=$pf ;; esac; done < "$top/NEAR_COPIES.tsv"
near() { local p=${1#"$top"/}; [ -n "${nbase[$p]:-}" ] || return 1
  cp "$top/${nbase[$p]}" "$2" && patch --quiet --no-backup-if-mismatch -r /dev/null "$2" < "$top/${npatch[$p]}"; }
mkdir -p "$out"
while read -r _ f; do
  mkdir -p "$out/$(dirname "$f")"
  src=$(at "$d/code_overrides/$f")
  if [ -n "$src" ]; then cp "$src" "$out/$f"; continue; fi
  near "$d/code_overrides/$f" "$out/$f" && continue
  src=$(at "$root/$f")
  if [ -n "$src" ]; then cp "$src" "$out/$f"; continue; fi
  near "$root/$f" "$out/$f" && continue
  echo "missing: $f"; exit 1
done < "$d/TREE.sha256"
(cd "$out" && sha256sum --quiet -c "$d/TREE.sha256") && echo "$m: $(wc -l < "$d/TREE.sha256") files, all match TREE.sha256 -> $out"
