#!/bin/bash
# usage: bash slow_net/rebuild_tree.sh <03_wheels_heading_sprint_chain|04_spike_thigh_clearance|05_pushes_1p6_exported_slow_calm> <out_dir>
# Rebuilds the code tree a stage trained with (repo root + the stage's overrides) and checks every file against its TREE.sha256.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); root=$(cd "$here/.." && pwd); top=$(cd "$root/.." && pwd)
m=$1 out=$2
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
# where a tree file is stored now: the warm-start params lost their warm/ level, the chain script sits in the stage folder
stored() { case "$1" in
  iterations/it10_heading/warm/*) echo "$d/code_overrides/iterations/it10_heading/${1#iterations/it10_heading/warm/}" ;;
  scripts/chain/chain_stage.sh) echo "$d/chain_stage.sh" ;;
  *) echo "$d/code_overrides/$1" ;; esac; }
# the tree's older copies of these two READMEs are not kept (the repo's own versions are in iterations/)
list=$(mktemp); trap 'rm -f "$list"' EXIT
grep -vE '  (iterations/it10_heading/README\.md|iterations/it9_straight/README\.md)$' "$d/TREE.sha256" > "$list"
mkdir -p "$out"
while read -r _ f; do
  mkdir -p "$out/$(dirname "$f")"
  s=$(stored "$f")
  src=$(at "$s")
  if [ -n "$src" ]; then cp "$src" "$out/$f"; continue; fi
  near "$s" "$out/$f" && continue
  src=$(at "$root/$f")
  if [ -n "$src" ]; then cp "$src" "$out/$f"; continue; fi
  near "$root/$f" "$out/$f" && continue
  src=$(at "$top/$f")   # files equal to the repo root's (shared robot model, meshes, package markers)
  if [ -n "$src" ]; then cp "$src" "$out/$f"; continue; fi
  near "$top/$f" "$out/$f" && continue
  echo "missing: $f"; exit 1
done < "$list"
(cd "$out" && sha256sum --quiet -c "$list") && echo "$m: $(wc -l < "$list") files, all match TREE.sha256 -> $out"
