import os, re, json, hashlib, sys
from pathlib import Path

ROOT = Path(r'C:\Users\julii\hubie')
PUB = ROOT / 'worker/public'

def sw_files(sw_path):
    sw = sw_path.read_text(encoding='utf-8')
    m = re.search(r'FILES=\[(.*?)\];', sw, re.S)
    if not m:
        return []
    return re.findall(r"'(/[^']+)'", m.group(1))

problems = []
for sw_rel in ['worker/public/madre/sw.js', 'madre/sw.js']:
    p = ROOT / sw_rel
    if not p.exists():
        continue
    urls = sw_files(p)
    missing = [u for u in urls if not (PUB / u.lstrip('/')).exists()]
    print(f'{sw_rel}: {len(urls)} precached, missing: {missing if missing else "none"}')
    if missing:
        problems.append((sw_rel, 'missing precached files', missing))

# snapshot más reciente
snaps = sorted((ROOT / 'data/backup').glob('*/manifest.json'))
if not snaps:
    problems.append(('data/backup', 'no hay manifest.json de snapshot', ''))
else:
    snap = snaps[-1]
    m = json.loads(snap.read_text(encoding='utf-8'))
    bad = []
    for item in m.get('archivos', []):
        src = item.get('origen', '').replace('C:/Users/julii/hubie/', str(ROOT) + '/').replace('\\', '/')
        p = Path(src)
        if not p.exists():
            bad.append((item.get('destino'), 'missing source', src))
            continue
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        if h != item.get('sha256'):
            bad.append((item.get('destino'), 'hash mismatch', h[:12], item.get('sha256', '')[:12]))
    print(f'\nsnapshot {snap.relative_to(ROOT)}: {len(m.get("archivos", []))} archivos, problemas: {len(bad)}')
    for b in bad:
        print('  ', b)
    if m.get('ok') is False or m.get('errores'):
        bad.append(('manifest', 'ok=false o errores', str(m.get('errores'))[:200]))
    problems.extend(('snapshot',) + b for b in bad)
    print('ok flag:', m.get('ok'), '| errores:', m.get('errores'))

print('\nRESULT:', 'OK' if not problems else f'{len(problems)} problema(s)')
sys.exit(1 if problems else 0)