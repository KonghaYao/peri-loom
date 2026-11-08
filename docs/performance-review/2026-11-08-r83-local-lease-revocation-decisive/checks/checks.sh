#!/bin/bash
# R83 revision 4 mechanical checks — the only entry point.
# PASS/FAIL is decided solely by the exit code of `check.py <ID>`.
set -u
REV=${REV:?set REV to the frozen commit}
REPO_ROOT=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
D=docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${OUT:-$HERE/raw}
mkdir -p "$OUT"
export REV D REPO_ROOT OUT
printf 'REV=%s\n' "$REV"
fail=0
ids=$(python3 "$HERE/check.py" --list)
n_reg=0
n_out=0
for id in $ids; do
  n_reg=$((n_reg+1))
  python3 "$HERE/check.py" "$id" >"$OUT/$id.log" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then printf 'CHECK %s PASS (rc=0)\n' "$id"; else printf 'CHECK %s FAIL (rc=%d)\n' "$id" "$rc"; fail=1; fi
  n_out=$((n_out+1))
done
printf 'CHECK-SUMMARY registered=%d emitted=%d fail=%d\n' "$n_reg" "$n_out" "$fail" | tee "$OUT/CHECK-SUMMARY"
printf 'CHECK-EXIT exit_code=%d\n' "$fail"
exit $fail
