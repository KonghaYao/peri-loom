# R76 Gate 0

Three arms on the same stack shape (image ghcr.io/konghayao/peri-loom:v1.2.8), 20
`[execute(SELECT 1), close]` json-pipeline requests each, worker diag sink
(`PERI_DIAG_SLOW=1`, `PERI_DIAG_RPC_LINK=1`) segmented by byte line count after a warmup
request.

| arm | worker | flag | validate_session | HTTP | dropped_events |
|---|---|---|---:|---|---|
| g0-a | baseline | unset | 20 | 20/20 200 | 0 |
| g0-b | candidate | unset (local default) | 0 (one validate_lease, not a session check) | 20/20 200 | 0 |
| g0-b0 | candidate | =0 | 20 | 20/20 200 | 0 |

`*.worker-env.txt` is the `/proc/<pid>/environ` proof captured by the driver
(`PERI_SESSION_VALIDATION_LOCAL=0` present only in the b0 arm). The raw driver output,
per-file diag counts, settle traces, launcher stop and audit chain evidence live in
`../legs/gate0/<arm>/`.
