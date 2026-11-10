import hashlib, pathlib, sys
root = pathlib.Path('rev11-copy')
rows = []
for line in (root/'MANIFEST.sha256').read_text().splitlines():
    if not line.strip() or line.startswith('#'): continue
    parts = line.split(None, 3)
    if len(parts) != 4:
        print('BADROW', line[:80]); continue
    sha, lines, size, path = parts
    rows.append((sha, int(lines), int(size), path))
print('rows', len(rows))
bad = 0
for sha, lines, size, path in rows:
    p = root/path
    if not p.is_file():
        print('MISSING', path); bad += 1; continue
    data = p.read_bytes()
    h = hashlib.sha256(data).hexdigest()
    nl = data.count(b'\n')
    if h != sha or nl != lines or len(data) != size:
        bad += 1
        print('MISMATCH', path, 'sha', h==sha, 'lines', nl==lines, (nl,lines), 'bytes', len(data)==size, (len(data),size))
print('bad', bad)
