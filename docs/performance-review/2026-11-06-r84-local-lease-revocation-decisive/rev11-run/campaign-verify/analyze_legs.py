import json, os, hashlib, subprocess, collections, sys
REV = "/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev11"
LEGS = os.path.join(REV, "legs")
REPO = "/private/tmp/r84-construction/wt"

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20), b''): h.update(b)
    return h.hexdigest()

plan=[]
for line in open(os.path.join(LEGS,'plan.txt')):
    if line.startswith('#') or not line.strip(): continue
    sc,proto,arm,rnd,idx,port,rerun = line.strip().split('|')
    plan.append(dict(scenario=sc,protocol=proto,arm=arm,round=int(rnd),index=int(idx),port=int(port),rerun=int(rerun)))
print("plan rows:", len(plan))
print("ports:", min(p['port'] for p in plan), max(p['port'] for p in plan), "unique", len({p['port'] for p in plan}))

dirs=sorted(d for d in os.listdir(LEGS) if os.path.isdir(os.path.join(LEGS,d)) and not d.startswith('_') and os.path.isfile(os.path.join(LEGS,d,'leg.txt')))
print("leg dirs:", len(dirs), "plan:", len(plan))

def leg_id(p):
    base = p['scenario'].split('.')[0].lower()
    return "%s-%s-%s-r%d-%d" % (base, p['protocol'], p['arm'].lower(), p['round'], p['index'])
expected = {leg_id(p): p for p in plan}
print("expected ids:", len(expected), "match dirs:", set(expected)==set(dirs))

# load ledger
rows=[json.loads(l) for l in open(os.path.join(LEGS,'LEDGER.jsonl')) if l.strip()]
print("ledger rows:", len(rows), "unique ids:", len({r['leg_id'] for r in rows}))
print("ledger id set == dirs:", {r['leg_id'] for r in rows}==set(dirs))

issues=[]
scen_counts=collections.Counter()
status_counts=collections.Counter()
audit_bad=[]
seats_bad=[]
fixtures=collections.Counter()
raw_by_leg={}
for d in dirs:
    p=expected[d]
    path=os.path.join(LEGS,d)
    meta=json.load(open(os.path.join(path,'meta.json')))
    scen_counts[(meta['scenario'],meta['status'])] += 1
    status_counts[meta['status']] += 1
    for k,exp in [('scenario',p['scenario']),('protocol',p['protocol']),('arm',p['arm']),('round',p['round']),('leg_index',p['index']),('leg_id',d)]:
        if meta.get(k)!=exp: issues.append("%s: meta.%s=%r != %r" % (d,k,meta.get(k),exp))
    port=(meta.get('preflight') or {}).get('port')
    if port!=p['port']: issues.append("%s: port %r != %r" % (d,port,p['port']))
    # stamps
    legtxt={}
    for line in open(os.path.join(path,'leg.txt')):
        if ':' in line:
            k,v=line.split(':',1); legtxt[k.strip()]=v.strip()
    st=meta.get('stamp') or {}
    for f in ['criteria_sha256','criteria_commit','freeze_tree','protocol_sha256','freeze_tag_object']:
        if legtxt.get(f)!=st.get(f): issues.append("%s: stamp %s leg.txt=%r meta=%r" % (d,f,legtxt.get(f),st.get(f)))
    if legtxt.get('criteria_sha256')!='f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff':
        issues.append("%s: criteria_sha256 %r" % (d,legtxt.get('criteria_sha256')))
    # audit chain
    ac=meta.get('audit_chain') or {}
    if not (ac.get('sequence_gap_count')==0 and ac.get('previous_mismatch_count')==0 and ac.get('head_equals_tail') is True):
        audit_bad.append((d,ac.get('sequence_gap_count'),ac.get('previous_mismatch_count'),ac.get('head_equals_tail')))
    # fixture
    fx=meta.get('fixture') or {}
    fixtures[(fx.get('threads'),fx.get('messages'),fx.get('chars'),fx.get('complete'))]+=1
    # seats after
    ma=(meta.get('metrics_after') or {}).get('platform') or {}
    for k in ['session_seats','active_permits','unknown_held_permits']:
        if ma.get(k)!=0:
            seats_bad.append((d,k,ma.get(k)))
    # raw
    rp=os.path.join(path,'raw.jsonl')
    if os.path.isfile(rp):
        raw_by_leg[d]=rp
        n=sum(1 for _ in open(rp))
        phases=collections.Counter()
        statuses=collections.Counter()
        outs=collections.Counter()
        h241=0
        for line in open(rp):
            r=json.loads(line)
            phases[r.get('phase')]+=1
            statuses[r.get('status')]+=1
            if 'outcome' in r: outs[r.get('outcome')]+=1
        meta_n=meta.get('samples_timed')
        exp_n=meta.get('frozen_samples_timed')
        print("RAW %-28s lines=%4d phases=%s status=%s timed=%s frozen=%s" % (d,n,dict(phases),dict(statuses),meta_n,exp_n))
    else:
        print("RAW %-28s MISSING (status=%s exception=%s)" % (d,meta.get('status'),str(meta.get('exception'))[:60]))

print("\nstatus counts:", dict(status_counts))
print("scenario/status:", sorted(scen_counts.items()))
print("fixtures:", fixtures)
print("audit_bad:", audit_bad)
print("seats_bad (first 12):", seats_bad[:12], "total", len(seats_bad))

# ledger cross-check
bad_anchor=[]
for r in rows:
    d=r['leg_id']
    meta=json.load(open(os.path.join(LEGS,d,'meta.json')))
    for k in ['scenario','arm','round','index']:
        pass
    # scenario/arm/round/index
    p=expected[d]
    if r['scenario']!=p['scenario'] or r['arm']!=p['arm'] or r['round']!=p['round'] or r['index']!=p['index']:
        bad_anchor.append((d,'plan'))
    rp=os.path.join(LEGS,d,'raw.jsonl')
    if r.get('raw_sha256'):
        if not os.path.isfile(rp): bad_anchor.append((d,'ledger raw_sha256 but no file'))
        elif sha(rp)!=r['raw_sha256']: bad_anchor.append((d,'raw sha mismatch'))
    else:
        if os.path.isfile(rp): bad_anchor.append((d,'no ledger sha but raw exists'))
    if meta.get('raw_sha256')!=r.get('raw_sha256'): bad_anchor.append((d,'meta/ledger raw sha differ'))
    if meta.get('start_utc')!=r.get('start_utc'): bad_anchor.append((d,'start differs'))
    if meta.get('end_utc')!=r.get('end_utc'): bad_anchor.append((d,'end differs'))
print("ledger anchor bad:", bad_anchor[:10], "total", len(bad_anchor))

# commits
out=subprocess.run(['git','-C',REPO,'log','--first-parent','--reverse','--format=%H%x09%s'],capture_output=True,text=True).stdout
legs_commits=[]
for line in out.splitlines():
    h,_,s=line.partition('\t')
    if s.startswith('r84-leg:'): legs_commits.append((h,s))
print("\nr84-leg commits (first-parent):", len(legs_commits))
# parse leg_id
import re
pat=re.compile(r'^r84-leg: leg_id=(\S+) scenario=(\S+) arm=(\S+) round=(\d+) index=(\d+) criteria_sha16=(\S+) freeze=(\S+)$')
parsed=[]; badmsg=[]
for h,s in legs_commits:
    m=pat.match(s)
    if not m: badmsg.append((h,s)); continue
    parsed.append((h,m.group(1),m.group(2),m.group(3),int(m.group(4)),int(m.group(5))))
print("parsed:", len(parsed), "badmsg:", badmsg[:3])
cur=[x for x in parsed if x[1] in set(dirs)]
print("current-epoch leg commits:", len(cur), "unique leg ids:", len({x[1] for x in cur}))
print("missing from commits:", sorted(set(dirs)-{x[1] for x in cur})[:5], "extra:", sorted({x[1] for x in cur}-set(dirs))[:5])
# duplicates
dup=[k for k,v in collections.Counter(x[1] for x in cur).items() if v>1]
print("duplicate leg ids in commits:", dup)
# campaign commit
out2=subprocess.run(['git','-C',REPO,'log','--first-parent','--format=%H%x09%s','-n','200'],capture_output=True,text=True).stdout
camp=[(h,s) for h,_,s in (l.partition('\t') for l in out2.splitlines()) if s.startswith('r84-campaign:')]
print("r84-campaign commits:", camp[:5])
