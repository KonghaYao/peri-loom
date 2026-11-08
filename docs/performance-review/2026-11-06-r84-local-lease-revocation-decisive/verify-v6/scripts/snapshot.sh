#!/bin/bash
# Read-only snapshot of the input set. Usage: bash snapshot.sh > out.txt
cd /private/tmp/r84-spec || exit 1
for f in r84-criteria-delta-v6.md v6-changelog.md r84-criteria-delta-v5.md v5-changelog.md \
         r84-criteria-delta-v4.md verify-v5/v5-audit.md; do
  if [ -f "$f" ]; then
    printf '%-40s ' "$f"
    printf 'sha256=%s ' "$(shasum -a 256 "$f" | awk '{print $1}')"
    printf 'lines=%s ' "$(wc -l < "$f" | tr -d ' ')"
    printf 'bytes=%s\n' "$(wc -c < "$f" | tr -d ' ')"
  fi
done
echo "---r83-criteria---"
printf '%-40s ' "criteria.json"
printf 'sha256=%s ' "$(shasum -a 256 /private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json | awk '{print $1}')"
printf 'lines=%s ' "$(wc -l < /private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json | tr -d ' ')"
printf 'bytes=%s\n' "$(wc -c < /private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json | tr -d ' ')"
echo "---git---"
cd /Users/kk/code/peri-loom && echo "HEAD=$(git rev-parse HEAD)" && git status --porcelain
