import importlib.util, os
CHK = "/private/tmp/r84-rev11-campaign-verify/wt-clone/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev11/checks/check.py"
spec = importlib.util.spec_from_file_location("r84check", CHK); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
src = m.Sources(m.DEFAULT_CRITERIA, m.DEFAULT_PINS, m.DEFAULT_THRESHOLDS, m.DEFAULT_DELTA, m.DEFAULT_FREEZE, m.DEFAULT_FREEZE_TXT)
legs = m.discover_legs(m.DEFAULT_DIR + "/legs")
data = []
data += m.g2_data(src, legs); data += m.g3_data(src, legs); data += m.g5_safety(src, legs); data += m.g6_data(src, legs)
np_rows = [r for r in data if (r.reason == m.NP_INSTRUMENT) or ("NP-INSTRUMENT" in (r.evidence or ""))]
print("rows with NP-INSTRUMENT (reason or evidence):", len(np_rows))
for r in np_rows: print(" ", r.id, r.status, "reason=", r.reason, "|", r.evidence)
print()
# gate-level NP-INSTRUMENT for full legs (H1 excluded so no crash) is in diag script; just report H1 arms state
h1 = [l for l in legs if l.key == "H1.content-20mb|json-cursor"]
print("H1 legs:", len(h1), "timed samples:", sum(len(m._leg_latency(l)) for l in h1))
