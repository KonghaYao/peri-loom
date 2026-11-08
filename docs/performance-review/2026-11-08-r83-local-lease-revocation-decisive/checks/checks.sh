#!/bin/bash
# R83 revision 7 mechanical checks — the only entry point.
# PASS/FAIL is decided solely by the exit code of `check.py <ID>`.
# C31/C32 verify the run transcript itself, so they run after the other 46
# checks have produced their logs and after a provisional CHECK-SUMMARY.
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
total=$(printf '%s\n' "$ids" | wc -l | tr -d ' ')
n_out=0
for id in $ids; do
  case "$id" in
    C31|C32) continue ;;
  esac
  n_out=$((n_out+1))
  python3 "$HERE/check.py" "$id" >"$OUT/$id.log" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then printf 'CHECK %s PASS (rc=0)\n' "$id"; else printf 'CHECK %s FAIL (rc=%d)\n' "$id" "$rc"; fail=1; fi
done
printf 'CHECK-SUMMARY registered=%d emitted=%d fail=%d\n' "$total" "$total" "$fail" > "$OUT/CHECK-SUMMARY"
for id in C31 C32; do
  n_out=$((n_out+1))
  python3 "$HERE/check.py" "$id" >"$OUT/$id.log" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then printf 'CHECK %s PASS (rc=0)\n' "$id"; else printf 'CHECK %s FAIL (rc=%d)\n' "$id" "$rc"; fail=1; fi
done
printf 'CHECK-SUMMARY registered=%d emitted=%d fail=%d\n' "$total" "$n_out" "$fail" | tee "$OUT/CHECK-SUMMARY"
printf 'CHECK-EXIT exit_code=%d\n' "$fail"
exit $fail
