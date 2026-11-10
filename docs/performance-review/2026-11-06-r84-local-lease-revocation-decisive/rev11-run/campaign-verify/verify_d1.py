import json, os, hashlib
B=json.load(open('/private/tmp/r84-rev11-campaign/stale-rundirs-before.json'))
root='/private/tmp/r84-stageA-exec/runs-prior-epoch-r84-rev9'
bad=[]; checked=0; bytes_total=0
for d,meta in B['detail'].items():
    rows={r['rel']:r for r in meta['rows']}
    actual=set()
    base=os.path.join(root,d)
    for dp,dn,fn in os.walk(base):
        for f in fn:
            p=os.path.join(dp,f); rel=os.path.relpath(p,base); actual.add(rel)
    missing=set(rows)-actual; extra=actual-set(rows)
    if missing: bad.append((d,'missing',len(missing),sorted(missing)[:3]))
    if extra: bad.append((d,'extra',len(extra),sorted(extra)[:3]))
    if len(rows)!=meta['files']: bad.append((d,'rowcount',len(rows),meta['files']))
    for rel,r in rows.items():
        p=os.path.join(base,rel)
        if not os.path.isfile(p): continue
        h=hashlib.sha256()
        with open(p,'rb') as fh:
            for chunk in iter(lambda: fh.read(1<<20), b''): h.update(chunk)
        got=h.hexdigest(); size=os.path.getsize(p)
        checked+=1; bytes_total+=size
        if got!=r['sha256'] or size!=r['bytes']:
            bad.append((d,rel,got[:12],r['sha256'][:12],size,r['bytes']))
            if len(bad)>10: break
print('dirs',len(B['detail']),'checked',checked,'bytes',bytes_total)
print('bad',len(bad)); print(bad[:5])
