import importlib.util, os, sys, json
CHK = "/private/tmp/r84-rev11-campaign-verify/wt-clone/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev11/checks/check.py"
spec = importlib.util.spec_from_file_location("r84check", CHK)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

src = m.Sources(m.DEFAULT_CRITERIA, m.DEFAULT_PINS, m.DEFAULT_THRESHOLDS,
                m.DEFAULT_DELTA, m.DEFAULT_FREEZE, m.DEFAULT_FREEZE_TXT)
legs = m.discover_legs(m.DEFAULT_DIR + "/legs")
print("legs discovered:", len(legs))
print("scenarios:", {s: sum(1 for l in legs if l.key == s) for s in sorted({l.key for l in legs})})

static = []
static += m.g1_frozen_pins(src, "/private/tmp/r83-construction/wt")
static += m.g2_static(src)
static += m.g3_static(src)
static += m.g4_static(src)
static += m.g6_static(src)
r83p = m.find_r83_criteria("/private/tmp/r83-construction/wt")
r83 = m.read_json(r83p) if r83p else None
a_res, a_details = m.evaluate_assertions(src, r83)
static += a_res
print("\n== static non-PASS ==")
for r in static:
    if r.status != "PASS":
        print(r.id, r.status, "|", r.evidence)

data = []
data += m.g2_data(src, legs)
data += m.g3_data(src, legs)
data += m.g5_safety(src, legs)
data += m.g6_data(src, legs)
print("\n== data non-PASS ==")
for r in data:
    if r.status != "PASS":
        print(r.id, r.status, "|", r.evidence)
print("\n== G6 rows (all) ==")
for r in data:
    if str(r.id).startswith("G6."):
        print(r.id, r.status, "|", r.evidence)

# diagnostic: same evaluation but H1 legs removed from the perf phase only
legs_noh1 = [l for l in legs if l.key != "H1.content-20mb|json-cursor"]
gate_results, perf_label, lines = m.evaluate_campaign(src, legs_noh1)
campaign_label = perf_label
final_label, lines2 = m.gate_mapping(perf_label, lines, static + data, m._priority(src))
print("\n== DIAGNOSTIC (H1 excluded from perf evaluation; NOT A VERDICT) ==")
for g, v in sorted(gate_results.items()):
    print("gate", g, "=", v["label"], v.get("reasons"), "|", v.get("evidence"))
print("campaign label:", campaign_label)
print("final label after gate_mapping:", final_label)
print("merge_allowed:", m.merge_permitted(final_label))
print("\n== evidence lines ==")
for l in lines:
    print(" ", l)
