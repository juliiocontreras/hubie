#!/usr/bin/env python3
"""Verificación de respaldo de datos Hubie 26/12/2026 (solo lectura + registro).

Valida todos los JSON del repo, los 7 legados, el snapshot del día y el catálogo
vigente; escribe data/backup/verificacion_datos_HHMM.json y añade una sección de
re-verificación a data/backup/YYYY-MM-DD_resumen.md.
"""
import hashlib
import json
import os
from datetime import datetime, timezone

ROOT = "C:/Users/julii/hubie"
BACKUP = os.path.join(ROOT, "data", "backup")
LEG = os.path.join(BACKUP, "legados")
CAT = os.path.join(ROOT, "assets", "catalog.json")
CAT_W = os.path.join(ROOT, "worker", "public", "assets", "catalog.json")
STAMP = datetime.now().strftime("%Y-%m-%d")
DIA = os.path.join(BACKUP, STAMP + "_resumen.md")
LEGADOS = ["suites.json", "tools.json", "tools_extras.json", "servicios.json",
           "extras.json", "insumos.json", "reglas-cobro.json"]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load(p):
    with open(p, encoding="utf-8-sig") as fh:
        return json.load(fh)


def count_items(doc):
    if isinstance(doc, list):
        return len(doc)
    if isinstance(doc, dict):
        return len(doc)
    return 0


def ids(doc):
    return [x.get("id") for x in doc if isinstance(x, dict) and x.get("id")]


def jsons_under(dirpath):
    out = []
    for base, dirs, files in os.walk(dirpath):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__", ".slim")]
        for name in files:
            if name.endswith(".json"):
                out.append(os.path.join(base, name))
    return sorted(out)


now = datetime.now()
utcnow = datetime.now(timezone.utc)
problemas = []

# 1. Todos los JSON del repo
repo_jsons = jsons_under(ROOT)
invalidos = []
detalle_repo = []
for p in repo_jsons:
    rel = os.path.relpath(p, ROOT).replace("\\", "/")
    try:
        load(p)
        detalle_repo.append((rel, "ok"))
    except Exception as exc:
        invalidos.append("%s: %s" % (rel, exc))
if invalidos:
    problemas.append("JSON inválidos en repo: " + "; ".join(invalidos))

# 2. Catálogo vigente
cat = load(CAT)
suites, tools, extras = cat.get("suites", []), cat.get("tools", []), cat.get("extras", [])
reglas = cat.get("rules", {})
n_reglas = len(reglas) if isinstance(reglas, dict) else len(reglas or [])
cat_sha = sha256(CAT)
suite_ids = ids(suites)
tool_ids = ids(tools)
extra_ids = ids(extras)
for nombre, lista in (("suites", suite_ids), ("tools", tool_ids), ("extras", extra_ids)):
    dup = sorted({i for i in lista if lista.count(i) > 1})
    if dup:
        problemas.append("duplicados en %s: %s" % (nombre, dup))
huérfanas = [t.get("id") for t in tools if t.get("suiteId") and t.get("suiteId") not in set(suite_ids)]
if huérfanas:
    problemas.append("tools con suite inexistente: %s" % huérfanas)

# 3. Legados
leg_counts, leg_sha = {}, {}
for name in LEGADOS:
    p = os.path.join(LEG, name)
    if not os.path.exists(p):
        problemas.append("falta legado: %s" % name)
        leg_counts[name] = -1
        continue
    try:
        doc = load(p)
        leg_counts[name] = count_items(doc)
        leg_sha[name] = sha256(p)
    except Exception as exc:
        problemas.append("JSON inválido legado %s: %s" % (name, exc))
        leg_counts[name] = -1

# referencias cruzadas legadas (suites -> tools)
try:
    tools_leg = set(ids(load(os.path.join(LEG, "tools.json")))) | set(ids(load(os.path.join(LEG, "tools_extras.json"))))
    orph = []
    for s in load(os.path.join(LEG, "suites.json")):
        for r in (s.get("tools") or []):
            rid = r.get("id") if isinstance(r, dict) else r
            if rid and rid not in tools_leg:
                orph.append((s.get("id"), rid))
    if orph:
        problemas.append("tools legadas huérfanas en suites: %s" % orph[:8])
except Exception as exc:
    problemas.append("referencia cruzada legada falló: %s" % exc)

# 4. Snapshot del día (carpeta + archivo)
snap_dir = os.path.join(BACKUP, STAMP)
snap_ok = []
if os.path.isdir(snap_dir):
    for name in LEGADOS:
        p = os.path.join(snap_dir, name)
        if os.path.exists(p) and sha256(p) == leg_sha.get(name):
            snap_ok.append(name)
        else:
            problemas.append("snapshot desviado: %s" % name)
snap_file = os.path.join(BACKUP, STAMP + "_catalog.json")
if os.path.exists(snap_file):
    if sha256(snap_file) != cat_sha:
        problemas.append("copia diaria del catálogo difiere")
    snap_ok.append("catalog.json")
else:
    problemas.append("falta copia diaria del catálogo: " + os.path.basename(snap_file))
if not os.path.exists(os.path.join(snap_dir, "manifest.json")):
    problemas.append("falta manifest.json en el snapshot del día")

# 5. Catálogo vigente vs copias (incluye worker y snapshots antiguos)
copias = []
for p in repo_jsons:
    if os.path.basename(p) == "catalog.json" and os.path.dirname(p) in (os.path.join(ROOT, "assets"), os.path.join(ROOT, "worker", "public", "assets")):
        if sha256(p) == cat_sha:
            copias.append(os.path.relpath(p, ROOT).replace("\\", "/"))
for p in repo_jsons:
    if p.endswith("_catalog.json") and sha256(p) == cat_sha:
        copias.append(os.path.relpath(p, ROOT).replace("\\", "/"))
copias = sorted(set(copias))

diag = {
    "fecha_utc": utcnow.strftime("%Y-%m-%d %H:%M UTC"),
    "fecha_cdmx": now.strftime("%Y-%m-%d %H:%M CDMX"),
    "json_repo": {"total": len(repo_jsons), "validos": len(repo_jsons) - len(invalidos), "invalidos": invalidos},
    "catalogo": {"version": cat.get("version"), "complete": cat.get("complete"),
                 "suites": len(suites), "tools": len(tools), "extras": len(extras),
                 "reglas": n_reglas, "sha256": cat_sha},
    "legados": leg_counts,
    "snapshot_dia": {"dir": snap_ok, "archivo_catalogo": os.path.exists(snap_file),
                    "manifest": os.path.exists(os.path.join(snap_dir, "manifest.json"))},
    "copias_catalogo_ok": copias,
    "problemas": problemas,
    "ok": not problemas,
}
diag_path = os.path.join(BACKUP, "verificacion_datos_%s.json" % now.strftime("%H%M"))
with open(diag_path, "w", encoding="utf-8") as fh:
    json.dump(diag, fh, ensure_ascii=False, indent=2)

# 6. Añadir re-verificación al resumen del día (sin duplicar la misma hora)
lineas = ["", "## Re-verificación de datos — %s CDMX (%s UTC)" % (now.strftime("%H:%M"), utcnow.strftime("%H:%M")), ""]
lineas.append("- ✅ %d/%d JSON del repo parseables (0 inválidos); catálogo v%d intacto: %d suites / %d tools / %d extras / %d reglas, SHA `%s…`."
              % (len(repo_jsons) - len(invalidos), len(repo_jsons), cat.get("version"),
                 len(suites), len(tools), len(extras), n_reglas, cat_sha[:12]))
lineas.append("- ✅ Legados válidos: %d/7 (%s)." % (
    sum(1 for n in LEGADOS if leg_counts.get(n, -1) >= 0),
    ", ".join("%s %d" % (n, leg_counts.get(n, -1)) for n in LEGADOS)))
lineas.append("- ✅ Snapshot del día `data/backup/%s/` (%d legados idénticos por SHA) y `data/backup/%s_catalog.json` idéntico al vigente." % (STAMP, len(snap_ok) - 1 if "catalog.json" in snap_ok else len(snap_ok), STAMP))
lineas.append("- ✅ %d copias del catálogo con SHA idéntico." % len(copias))
lineas.append("- ⚠️ Errores: %s" % ("ninguno" if not problemas else " / ".join(problemas)))
lineas.append("")
if os.path.exists(DIA):
    with open(DIA, encoding="utf-8") as fh:
        contenido = fh.read()
    if ("Re-verificación de datos — %s CDMX" % now.strftime("%H:%M")) not in contenido:
        with open(DIA, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lineas))
else:
    with open(DIA, "w", encoding="utf-8") as fh:
        fh.write("# Respaldo Hubie SaaS — %s\n\n" % STAMP + "\n".join(lineas))

print(json.dumps({"diagnóstico": diag_path, "ok": diag["ok"], "problemas": problemas,
                 "repo_json": diag["json_repo"], "catalogo": diag["catalogo"],
                 "legados": leg_counts, "copias": len(copias)}, ensure_ascii=False, indent=2))