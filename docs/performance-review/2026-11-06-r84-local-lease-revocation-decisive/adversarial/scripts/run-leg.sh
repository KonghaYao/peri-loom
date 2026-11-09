#!/bin/bash
# Run one r84 adversarial leg on a fresh stack, fresh volume and fresh run directory.
#
#   ./run-leg.sh <am1|am2|am5|am12> <port> [extra args...]
#
# Every leg re-uses the candidate launcher, platform and worker binaries named in
# the round brief; the frozen fixture is the R56 seed script.  Nothing under
# prototypes/ is written: the run directory and volume live under
# /private/tmp/r84-stageA-exec/runs/<leg>.
set -uo pipefail
ulimit -n 92160
LEG="${1:?leg required}"
PORT="${2:?port required}"
shift 2

W=/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
RUN=/private/tmp/r84-stageA-exec/runs/$LEG
BIN=/private/tmp/r84-stageA-exec/bin
SRC=/private/tmp/r84-stageA-exec/src
FIXTURE=/private/tmp/r84-construction/wt/docs/performance-review/2026-11-04-r56-cursor-page-pipeline/fixture/seed_fixture.py

mkdir -p "$RUN" "$RUN/run" "$RUN/diag"
chmod 700 "$RUN" "$RUN/run" "$RUN/diag"

case "$LEG" in
  am1) OUT="$W/adversarial/AM-1" ;;
  am2) OUT="$W/adversarial/AM-2" ;;
  am5) OUT="$W/adversarial/AM-5" ;;
  am12) OUT="$W/adversarial/AM-12" ;;
  *) echo "unknown leg $LEG" >&2; exit 2 ;;
esac

exec python3 "$W/adversarial/scripts/adversarial_formal.py" \
  --leg "$LEG" \
  --run-dir "$RUN/run" \
  --out "$OUT" \
  --dev-py "$SRC/cand/prototypes/v1/platform/dev.py" \
  --platform "$BIN/peri-platform-cand" \
  --worker "$BIN/peri-loom-cand" \
  --peri "$BIN/peri" \
  --port "$PORT" \
  --seed "$FIXTURE" \
  --launcher-log "$RUN/launcher.log" \
  --diag-dir "$RUN/diag" \
  --credential-file "$RUN/credential.txt" \
  --interval-ms 50 \
  "$@"
