import importlib.util, collections
CHK="/private/tmp/r84-rev11-campaign-verify/wt-clone/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev11/checks/check.py"
spec=importlib.util.spec_from_file_location("c",CHK); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
src=m.Sources(m.DEFAULT_CRITERIA,m.DEFAULT_PINS,m.DEFAULT_THRESHOLDS,m.DEFAULT_DELTA,m.DEFAULT_FREEZE,m.DEFAULT_FREEZE_TXT)
legs=m.discover_legs(m.DEFAULT_DIR+"/legs")
static=[]; static+=m.g1_frozen_pins(src,"/private/tmp/r83-construction/wt"); static+=m.g2_static(src); static+=m.g3_static(src); static+=m.g4_static(src); static+=m.g6_static(src)
r83p=m.find_r83_criteria("/private/tmp/r83-construction/wt"); r83=m.read_json(r83p)
a,ad=m.evaluate_assertions(src,r83); static+=a
data=[]; data+=m.g2_data(src,legs); data+=m.g3_data(src,legs); data+=m.g5_safety(src,legs); data+=m.g6_data(src,legs)
rows=static+data
print("rows",len(rows), collections.Counter(r.status for r in rows))
for r in rows:
    if r.status!="PASS": print("NONPASS",r.id,r.status,"reason=",r.reason,"|",(r.evidence or "")[:100])
print("NP-INSTRUMENT rows:",[r.id for r in rows if r.reason==m.NP_INSTRUMENT or "NP-INSTRUMENT" in (r.evidence or "")])
