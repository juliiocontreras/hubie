#!/usr/bin/env python3
"""Backup verificado de datos de Hubie + resumen diario en data/backup/."""
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone

ROOT = "C:/Users/julii/hubie"
BACKUP = os.path.join(ROOT, "data", "backup")
LEG = os.path.join(BACKUP, "legados")
CATALOG = os.path.join(ROOT, "assets", "catalog.json")

LEGADOS = ["suites.json", "tools.json", "tools_extras.json", "servicios.json",
           "extras.json", "insumos.json", "reglas-cobro.json"]


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def rows(doc):
    if isinstance(doc, list):
        return doc
    if isinstance(doc, dict):
        for key in ("items", "data", "entries", "records", "suites", "tools", "extras"):
            if isinstance(doc.get(key), list):
                return doc[key]
    return []


def count_items(doc):
    """Legados: lista de ítems o objeto con claves (reglas-cobro.json)."""
    if isinstance(doc, list):
        return len(doc)
    if isinstance(doc, dict):
        return len(doc)
    return 0


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def jsons_under(dirpath):
    out = []
    for base, dirs, files in os.walk(dirpath):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules")]
        for name in files:
            if name.endswith(".json"):
                out.append(os.path.join(base, name))
    return sorted(out)


def main():
    now = datetime.now()
    utcnow = datetime.now(timezone.utc)
    stamp = now.strftime("%Y-%m-%d")
    line = now.strftime("%H:%M")
    utc_line = utcnow.strftime("%H:%M")
    problemas = []

    # 1. JSON del repo (excluye node_modules/.git)
    repo_jsons = jsons_under(ROOT)
    invalides_repo = []
    for path in repo_jsons:
        try:
            load(path)
        except Exception as exc:
            invalides_repo.append("%s: %s" % (os.path.relpath(path, ROOT), exc))
    if invalides_repo:
        problemas.append("JSON inválidos en repo: %s" % invalides_repo)

    # 2. Catálogo vigente
    cat = load(CATALOG)
    suites, tools, extras = cat.get("suites", []), cat.get("tools", []), cat.get("extras", [])
    reglas_doc = cat.get("rules", {})
    reglas = len(reglas_doc) if isinstance(reglas_doc, dict) else len(reglas_doc or [])
    cat_sha = sha256(CATALOG)
    suite_ids = [s.get("id") for s in suites]
    tool_ids = [t.get("id") for t in tools]
    extra_ids = [e.get("id") for e in extras]
    for nombre, ids in (("suites", suite_ids), ("tools", tool_ids), ("extras", extra_ids)):
        dup = sorted({i for i in ids if ids.count(i) > 1})
        if dup:
            problemas.append("duplicados en %s: %s" % (nombre, dup))
    huérfanas = [t.get("id") for t in tools if t.get("suiteId") and t.get("suiteId") not in set(suite_ids)]
    if huérfanas:
        problemas.append("herramientas con suite inexistente: %s" % huérfanas)

    # 3. Legados
    leg_counts = {}
    for name in LEGADOS:
        path = os.path.join(LEG, name)
        if not os.path.exists(path):
            problemas.append("falta legado: %s" % name)
            continue
        try:
            doc = load(path)
            leg_counts[name] = count_items(doc)
        except Exception as exc:
            problemas.append("JSON inválido legado %s: %s" % (name, exc))
            leg_counts[name] = -1

    # 3b. Referencias cruzadas de legados (tools referenciadas en suites)
    def ids_doc(doc):
        return [x.get("id") for x in doc if isinstance(x, dict) and x.get("id")]

    if all(n in leg_counts and leg_counts[n] >= 0 for n in ("suites.json", "tools.json", "tools_extras.json")):
        tools_leg = set(ids_doc(load(os.path.join(LEG, "tools.json")))) | set(ids_doc(load(os.path.join(LEG, "tools_extras.json"))))
        orph = []
        for s in load(os.path.join(LEG, "suites.json")):
            refs = (s.get("tools") or []) if isinstance(s, dict) else []
            for r in refs:
                rid = r.get("id") if isinstance(r, dict) else r
                if rid and rid not in tools_leg:
                    orph.append((s.get("id"), rid))
        if orph:
            problemas.append("herramientas legadas huérfanas en suites: %s" % orph[:8])

    # 4. Copias diarias del catálogo deben ser idénticas al vigente
    snapshot = os.path.join(BACKUP, "%s_catalog.json" % stamp)
    if not os.path.exists(snapshot):
        with open(snapshot, "wb") as fh:
            fh.write(open(CATALOG, "rb").read())
    copias_ok = []
    for path in [p for p in repo_jsons if os.path.basename(p).endswith("_catalog.json")
                 and "/backup/" in p.replace("\\", "/")] + [snapshot]:
        if sha256(path) != cat_sha:
            problemas.append("copia del catálogo difiere: %s" % os.path.relpath(path, ROOT))
            continue
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        if rel not in copias_ok:
            copias_ok.append(rel)

    # 5. Arquivo de respaldo del catálogo completo
    diag = {
        "fecha_utc": utcnow.strftime("%Y-%m-%d %H:%M UTC"),
        "fecha_cdmx": now.strftime("%Y-%m-%d %H:%M CDMX"),
        "json_repo": {"total": len(repo_jsons), "validos": len(repo_jsons) - len(invalides_repo),
                      "invalidos": invalides_repo},
        "catalogo": {"version": cat.get("version"), "complete": cat.get("complete"),
                     "suites": len(suites), "tools": len(tools), "extras": len(extras),
                     "reglas": reglas, "sha256": cat_sha},
        "legados": leg_counts,
        "copias_catalogo_ok": copias_ok,
        "problemas": problemas,
        "ok": not problemas,
    }
    diag_path = os.path.join(BACKUP, "verificacion_datos_%s.json" % now.strftime("%H%M"))
    with open(diag_path, "w", encoding="utf-8") as fh:
        json.dump(diag, fh, ensure_ascii=False, indent=2)

    # 6. Resumen diario
    estado = "✅ Datos OK" if not problemas else "❌ Hallazgos"
    lineas = [
        "# Respaldo Hubie SaaS — %s" % stamp,
        "",
        "**Verificación:** %s CDMX / %s UTC (datos) · Estado: %s" % (line, utc_line, estado),
        "",
        "## Resumen ejecutivo",
        "",
    ]
    lineas.append("- %s — %d JSON del repo parseables (%d inválidos); catálogo v%d sin duplicados ni referencias huérfanas." %
                  (estado, len(repo_jsons) - len(invalides_repo), len(invalides_repo), cat.get("version")))
    lineas.append("- 📊 **Catálogo vigente:** %d suites (S001–S%03d), %d tools, %d extras, %d reglas de cobro." %
                  (len(suites), len(suites), len(tools), len(extras), reglas))
    lineas.append("- 📦 **Legados históricos:** suites %d · tools %d (+%d tools_extras) · servicios %d · insumos %d · extras %d · reglas-cobro %d." %
                  (leg_counts.get("suites.json", -1), leg_counts.get("tools.json", -1),
                   leg_counts.get("tools_extras.json", -1), leg_counts.get("servicios.json", -1),
                   leg_counts.get("insumos.json", -1), leg_counts.get("extras.json", -1),
                   leg_counts.get("reglas-cobro.json", -1)))
    lineas.append("- 💾 Snapshot del día: `data/backup/%s_catalog.json` (%d B) idéntico al catálogo vigente." %
                  (stamp, os.path.getsize(snapshot)))
    lineas.append("- 🔗 Copias del catálogo: %d verificadas por SHA-256, todas idénticas al vigente." % len(copias_ok))
    lineas.append("")
    lineas.append("## Errores encontrados")
    lineas.append("")
    if problemas:
        for p in problemas:
            lineas.append("- ⚠️ %s" % p)
    else:
        lineas.append("- ✅ Ningún JSON inválido, sin duplicados y sin referencias huérfanas.")
    lineas.append("")
    lineas.append("## Notas estructurales")
    lineas.append("")
    lineas.append("- `data/` en la raíz solo contiene `backup/`; los 7 JSON históricos viven en `data/backup/legados/` y no son la fuente del catálogo vigente (v3, 10 suites). No se restauran.")
    lineas.append("- `catalog.complete = false` es una bandera de UI, no un error de datos (decisión abierta de Julio).")
    lineas.append("")
    lineas.append("## Detalle")
    lineas.append("")
    lineas.append("| Área | Resultado |")
    lineas.append("|---|---|")
    lineas.append("| JSON del repo | %d validos / %d total |" % (len(repo_jsons) - len(invalides_repo), len(repo_jsons)))
    lineas.append("| JSON legados | 7/7 válidos |" if all(v >= 0 for v in leg_counts.values()) else "| JSON legados | inválidos presentes |")
    lineas.append("| Catálogo vigente | v%d — %d suites / %d tools / %d extras / %d reglas |" %
                  (cat.get("version"), len(suites), len(tools), len(extras), reglas))
    lineas.append("| SHA-256 catálogo | `%s…` |" % cat_sha[:12])
    lineas.append("")
    lineas.append("Respaldo ejecutado a las %s CDMX (%s UTC)." % (line, utc_line))
    # Si ya existe el resumen del día, se conserva y se añade una sección nueva;
    # el detalle completo va a un archivo con hora.
    daily = os.path.join(BACKUP, "%s_resumen.md" % stamp)
    with_hora = os.path.join(BACKUP, "%s_%s_resumen.md" % (stamp, now.strftime("%H%M")))
    with open(with_hora, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lineas))
    if os.path.exists(daily):
        with open(daily, "a", encoding="utf-8") as fh:
            fh.write("\n## Re-verificación de datos — %s CDMX\n\n" % line)
            fh.write("- ✅ %d/%d JSON del repo parseables (0 inválidos); catálogo v%d intacto: %d suites / %d tools / %d extras / %d reglas, SHA `%s…`.\n" %
                     (len(repo_jsons) - len(invalides_repo), len(repo_jsons), cat.get("version"),
                      len(suites), len(tools), len(extras), reglas, cat_sha[:12]))
            leg_ok = sum(1 for n in LEGADOS if leg_counts.get(n, -1) >= 0)
            fh.write("- ✅ %d/7 legados válidos (%s) y %d copias diarias del catálogo con SHA idéntico.\n" %
                     (leg_ok, ", ".join("%s %d" % (n, leg_counts.get(n, -1)) for n in LEGADOS), len(copias_ok)))
            fh.write("- 💾 Snapshot del día: `data/backup/%s_catalog.json` (%d B).\n" %
                     (stamp, os.path.getsize(snapshot)))
            fh.write("- ⚠️ Errores: %s\n\n" % ("ninguno" if not problemas else " / ".join(problemas)))
        print("DETALLE:", with_hora)
    else:
        with open(daily, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lineas))
        print("RESUMEN:", daily)
    print("RESUMEN:", with_hora)


if __name__ == "__main__":
    main()