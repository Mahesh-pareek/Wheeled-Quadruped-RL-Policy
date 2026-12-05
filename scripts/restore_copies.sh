#!/bin/bash
# Files that were byte-identical copies of another tracked file are stored once; COPIES.tsv lists each removed copy,
# its sha256 and the kept file it equals. This puts the copies back (or takes them out again), for tools that expect
# a folder's full layout, such as copying multi_net_policy_training/stride_v3/ over a checkout.
# Near-copies (a stage's or trainer's version of a shared file) are stored as a patch against the shared file;
# NEAR_COPIES.tsv lists each with its sha256, base file, patch (<path>.patch, next to where the file goes) and file mode, and this
# script rebuilds them too (after the byte-identical copies), with GNU patch.
#
#   bash scripts/restore_copies.sh [--clean] [path prefix ...]
#
# Without a prefix every copy is restored; with one, only the copies under it (e.g. multi_net_policy_training/stride_v3/).
# Each restored file is checked against its sha256. --clean removes restored copies again (only files whose content
# still matches). rebuild_tree.sh reads COPIES.tsv directly and needs no restore.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
clean=0; [ "${1:-}" = --clean ] && { clean=1; shift; }
n=0
while IFS=$'\t' read -r sha copy kept; do
  case "$sha" in '#'*|'') continue ;; esac
  if [ $# -gt 0 ]; then
    hit=0; for p in "$@"; do case "$copy" in "$p"*) hit=1 ;; esac; done
    [ $hit = 1 ] || continue
  fi
  dst=$root/$copy
  if [ $clean = 1 ]; then
    [ -f "$dst" ] && [ "$(sha256sum < "$dst" | cut -d' ' -f1)" = "$sha" ] && { rm "$dst"; n=$((n + 1)); }
    continue
  fi
  [ -f "$dst" ] && continue
  mkdir -p "$(dirname "$dst")"; cp "$root/$kept" "$dst"
  [ "$(sha256sum < "$dst" | cut -d' ' -f1)" = "$sha" ] || { echo "FAILED: $copy does not match its sha256"; exit 1; }
  n=$((n + 1))
done < "$root/COPIES.tsv"
m=0
while IFS=$'\t' read -r sha copy base pf mode; do
  case "$sha" in '#'*|'') continue ;; esac
  if [ $# -gt 0 ]; then
    hit=0; for p in "$@"; do case "$copy" in "$p"*) hit=1 ;; esac; done
    [ $hit = 1 ] || continue
  fi
  dst=$root/$copy
  if [ $clean = 1 ]; then
    [ -f "$dst" ] && [ "$(sha256sum < "$dst" | cut -d' ' -f1)" = "$sha" ] && { rm "$dst"; m=$((m + 1)); }
    continue
  fi
  [ -f "$dst" ] && continue
  mkdir -p "$(dirname "$dst")"; cp "$root/$base" "$dst"
  patch --quiet --no-backup-if-mismatch -r /dev/null "$dst" < "$root/$pf" || { echo "FAILED: patch for $copy"; exit 1; }
  [ "$mode" = 100755 ] && chmod +x "$dst"
  [ "$(sha256sum < "$dst" | cut -d' ' -f1)" = "$sha" ] || { echo "FAILED: $copy does not match its sha256"; exit 1; }
  m=$((m + 1))
done < "$root/NEAR_COPIES.tsv"
[ $clean = 1 ] && echo "removed $n restored copies and $m near-copies" \
  || echo "restored $n copies (all match COPIES.tsv) and $m near-copies (all match NEAR_COPIES.tsv)"
