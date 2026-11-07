#!/usr/bin/env bash
# R75 verification dispatcher.
#
# The production launcher starts the authority, the authority verifier and every
# owned worker from one PERI_RUST_BINARY path, and its safe_environment() passes
# only PATH/HOME/TMPDIR/LANG/TZ to children (so a caller-supplied env var cannot
# reach the dispatcher). The two binaries are therefore addressed by the fixed
# mount paths below.
#
# To keep the A/B attributable to the worker alone, every role except
# owned-worker goes to the baseline binary and owned-worker goes to the
# side-specific worker binary. Both sides run the same baseline authority; only
# the worker executable differs.
set -euo pipefail

BASE=/usr/local/bin/peri-loom-v1-base
SIDE=/usr/local/bin/peri-loom-v1-side

case "${1:-}" in
  owned-worker)
    exec "$SIDE" "$@"
    ;;
  *)
    exec "$BASE" "$@"
    ;;
esac
