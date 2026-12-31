"""QA PPA 31/12/2026 — barrida estática reproducible.

Comprueba sin red ni credenciales:
  1. JSON: parseo + claves duplicadas.
  2. JS/MJS: sintaxis con node --check.
  3. madre/app.html: recursos locales existentes (excluye endpoints /api/).
  4. madre/sw.js: precache presente en worker/public/.
  5. assets/ vs worker/public/assets y madre/ vs worker/public/madre: drift de build.
Salida: resumen por bloque y código de salida != 0 si algo falla.
"""
import json, os, subprocess, sys
from collections import Counter

ROOT = '.'
SKIP = {'node_modules', '.git', '__pycache__', '.pytest_cache'}


def walk():
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP]
        for f in fn:
            yield os.path.join(dp, f)


def read(p):
    try:
        return open(p, encoding='utf-8').read()
    except OSError:
        return ''


failures = []


def check(name, ok, detail=''):
    print(f'  [{"OK" if ok else "FAIL"}] {name}' + (f' — {detail}' if detail else ''))
    if not ok:
        failures.append(name)


print('=== 1. JSON ===')
jsons = [p for p in walk() if p.lower().endswith('.json') and 'package-lock' not in p]


def hook(pairs):
    seen = set()
    for k, v in pairs:
        if k in seen:
            raise ValueError(f'clave duplicada: {k}')
        seen.add(k)
    return dict(pairs)


bad = []
for p in jsons:
    try:
        json.load(open(p, encoding='utf-8'), object_pairs_hook=hook)
    except Exception as e:
        bad.append((p, str(e)))
check(f'{len(jsons)} JSON válidos y sin claves duplicadas', not bad, f'{len(bad)} fallos')
for p, e in bad[:10]:
    print('     ', p, e)

print('\n=== 2. SINTAXIS JS ===')
jsfiles = [p for p in walk() if p.lower().endswith(('.js', '.mjs'))]
bad_js = []
for p in jsfiles:
    r = subprocess.run(['node', '--check', p], capture_output=True, text=True)
    if r.returncode != 0:
        bad_js.append((p, r.stderr.splitlines()[:1]))
check(f'{len(jsfiles)} archivos JS/MJS con sintaxis válida', not bad_js, f'{len(bad_js)} fallos')
for p, e in bad_js[:10]:
    print('     ', p, e)

print('\n=== 3. madre/app.html — RECURSOS LOCALES ===')
html = read('madre/app.html')
refs = {r.split('?')[0].split('#')[0] for r in __import__('re').findall(r'(?:src|href)="([^"]+)"', html)}
missing = []
for r in sorted(refs):
    if r.startswith(('http:', 'https:', '//', 'data:', 'mailto:', '/api/')):
        continue
    cands = [os.path.join('worker', 'public', r.lstrip('/')), os.path.join('.', r.lstrip('/')),
             os.path.join('madre', r)]
    if not any(os.path.exists(c) for c in cands):
        missing.append(r)
check(f'{len(refs)} referencias resolubles (excl. /api/)', not missing, f'{len(missing)} ausentes')
for m in missing[:10]:
    print('     ', m)

print('\n=== 4. madre/sw.js — PRECACHE ===')
sw = read('madre/sw.js')
entries = __import__('re').findall(r"['\"]([^'\"]+\.(?:html|js|css|json|png|webp|svg))['\"]", sw)
missing_sw = [c for c in entries if not os.path.exists(os.path.join('worker', 'public', c.lstrip('/')))]
check(f'{len(entries)} entradas de precache presentes', not missing_sw, f'{len(missing_sw)} ausentes')
for m in missing_sw[:10]:
    print('     ', m)

print('\n=== 5. DRIFT DE BUILD ===')
pairs = [('assets', 'worker/public/assets'), ('madre', 'worker/public/madre')]
drift = 0
for a, b in pairs:
    if not os.path.isdir(a) or not os.path.isdir(b):
        continue
    fa = {os.path.relpath(os.path.join(dp, f), a) for dp, _, fn in os.walk(a) for f in fn}
    fb = {os.path.relpath(os.path.join(dp, f), b) for dp, _, fn in os.walk(b) for f in fn}
    diff = fa ^ fb
    same = all(open(os.path.join(a, x), 'rb').read() == open(os.path.join(b, x), 'rb').read()
               for x in fa & fb)
    if diff or not same:
        drift += 1
        print(f'      {a} vs {b}: {len(diff)} rutas distintas, contenido igual={same}')
check('build worker/public en sync con assets/ y madre/', drift == 0, f'{drift} pair(s) desalineados')

print('\n=== RESUMEN ===')
total = len(jsons) + len(jsfiles) + len(refs) + len(entries)
print(f'  comprobaciones: {total}  fallos: {len(failures)}')
if failures:
    print('  fallos:')
    for f in failures:
        print('   -', f)
sys.exit(1 if failures else 0)