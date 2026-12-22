#!/usr/bin/env python3
"""QA datos: suites/tools/extras/servicios/insumos/coherencia entre catálogo y legados."""
import json, os, sys, datetime
from collections import Counter

ROOT = "C:/Users/julii/hubie"
LEG = os.path.join(ROOT, "data", "backup", "legados")
CAT = os.path.join(ROOT, "assets", "catalog.json")
REPORT = os.path.join(ROOT, "data", "backup", "qa_datos.json")

def load(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)

def ids(rows):
    if isinstance(rows, dict):
        return set(rows.keys())
    return {r.get("id") for r in rows if isinstance(r, dict) and r.get("id")}

def main():
    problemas = []
    info = {}
    cat = load(CAT)
    suites = cat.get("suites", [])
    tools = cat.get("tools", [])
    extras = cat.get("extras", [])
    suite_ids = {s.get("id") for s in suites if s.get("id")}
    tool_ids = {t.get("id") for t in tools if t.get("id")}
    extra_ids = {e.get("id") for e in extras if e.get("id")}
    info["catalog"] = {"suites": len(suites), "tools": len(tools), "extras": len(extras),
                       "version": cat.get("version"), "complete": cat.get("complete")}
    # duplicados en catálogo
    for nombre, rows in (("suites", suites), ("tools", tools), ("extras", extras)):
        c = Counter(r.get("id") for r in rows if r.get("id"))
        dup = [k for k, v in c.items() if v > 1]
        if dup:
            problemas.append("catálogo %s duplicados: %s" % (nombre, dup))
    # referencias herramienta -> suite
    orphan_tools = [t.get("id") for t in tools if t.get("suiteId") and t.get("suiteId") not in suite_ids]
    if orphan_tools:
        problemas.append("herramientas con suite inexistente: %s" % orphan_tools)
    # suites sin herramientas (posible) - solo se reportan como aviso
    no_tools = [s.get("id") for s in suites if s.get("id") and not any(t.get("suiteId") == s.get("id") for t in tools)]
    info["suites_sin_herramientas"] = no_tools
    # legados
    legado = {}
    for nombre in ["suites.json", "tools.json", "tools_extras.json", "servicios.json",
                   "extras.json", "insumos.json", "reglas-cobro.json"]:
        p = os.path.join(LEG, nombre)
        if not os.path.exists(p):
            problemas.append("falta legado: %s" % nombre)
            continue
        try:
            legado[nombre] = load(p)
        except Exception as e:
            problemas.append("JSON inválido %s: %s" % (nombre, e))
    # referencias entre legados
    def rows(d):
        if isinstance(d, list):
            return d
        if isinstance(d, dict):
            for k in ("items", "data", "entries", "records"):
                if isinstance(d.get(k), list):
                    return d[k]
        return []
    leg_suites = ids(rows(legado.get("suites.json", {})))
    leg_tools = ids(rows(legado.get("tools.json", {})))
    leg_extras = ids(rows(legado.get("tools_extras.json", {})))
    info["legados"] = {k: len(rows(v)) for k, v in legado.items()}
    # tools_extras -> suites?
    for nombre in ("tools_extras.json",):
        d = legado.get(nombre, {})
        if isinstance(d, dict) and "suites" in d:
            pass
    # coherencia interna del catálogo vigente (assets/catalog.json, v3)
    def chequeo_fila(nombre, filas, precio_requerido=False):
        for r in filas:
            if not isinstance(r, dict):
                problemas.append("%s: fila no es objeto" % nombre)
                continue
            if not r.get("id") or not r.get("name"):
                problemas.append("%s: fila sin id/name: %s" % (nombre, str(r)[:80]))
            if precio_requerido and not isinstance(r.get("price"), (int, float)):
                problemas.append("%s %s: price no numérico" % (nombre, r.get("id")))
    chequeo_fila("suite", suites, precio_requerido=True)
    chequeo_fila("tool", tools)
    chequeo_fila("extra", extras)
    for t in tools:
        if t.get("included") and t.get("price") not in (0, None):
            problemas.append("tool %s: included=true pero price=%s" % (t.get("id"), t.get("price")))
        if not t.get("included") and isinstance(t.get("price"), (int, float)) and t["price"] <= 0:
            problemas.append("tool %s: tool no incluido sin precio" % t.get("id"))
    for s in suites:
        if not isinstance(s.get("price"), (int, float)) or s["price"] <= 0:
            problemas.append("suite %s: price inválido" % s.get("id"))
        if not isinstance(s.get("users"), int) or s["users"] < 1:
            problemas.append("suite %s: users inválido" % s.get("id"))
    # catálogo vs legados: los legados son respaldo histórico INCOMPATIBLE
    # (ver comentario en platform/catalog.mjs: no derivar precios de data/suites.json),
    # así que las diferencias de ID se reportan como información, no como error.
    # duplicados dentro de legados
    for nombre, key in (("tools.json", "id"), ("suites.json", "id")):
        d = legado.get(nombre, {})
        rs = rows(d)
        c = Counter(r.get(key) for r in rs if isinstance(r, dict) and r.get(key))
        dup = [k for k, v in c.items() if v > 1]
        if dup:
            problemas.append("legado %s duplicados: %s" % (nombre, dup[:10]))
    # servicios/insumos: estructura
    for nombre in ("servicios.json", "insumos.json", "reglas-cobro.json"):
        d = legado.get(nombre, {})
        if not isinstance(d, (list, dict)):
            problemas.append("%s con tipo inesperado: %s" % (nombre, type(d).__name__))
    # decisiones abiertas (no son errores de JSON: el catálogo v3 sí es válido)
    decisiones = []
    if cat.get("complete") is not True:
        decisiones.append({
            "titulo": "catalog.complete = false",
            "detalle": ("assets/catalog.json v3 es el catálogo vigente (10 Suites, 41 Tools, 6 extras) "
                        "y ningún panel ni endpoint lee esta bandera; el Resumen del admin muestra 10/41 "
                        "como si fuera completo. Los legados S011-S014 y T032-T034 son formatos antiguos "
                        "incompatibles (platform/catalog.mjs no deriva precios de data/suites.json). "
                        "Requiere decisión de Julio."),
            "opciones": [
                "A: fijar \"complete\": true + checksum del .xlsx origen",
                "B: incorporar S011-S014 y T032-T034 al catálogo",
                "C: dejar false y añadir aviso en el Resumen del admin",
            ],
        })
    if leg_tools or leg_suites:
        info["legados_vs_catalogo"] = {
            "tools_en_legado_no_en_catalogo": sorted(leg_tools - tool_ids)[:15] if leg_tools else [],
            "suites_en_legado_no_en_catalogo": sorted(leg_suites - suite_ids)[:15] if leg_suites else [],
            "nota": "respaldo histórico incompatible, no es error de datos",
        }
    out = {"fecha": datetime.date.today().isoformat(), "info": info,
           "problemas": problemas, "decisiones": decisiones, "ok": not problemas}
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()