#!/usr/bin/env python3
"""QA de datos 27/12: coherencia suites/tools, duplicados y tipos."""
import json
import os
import sys
from datetime import datetime

ROOT = "C:/Users/julii/hubie"
DAY = "data/backup/2026-12-27"


def load(name):
    path = os.path.join(ROOT, DAY, name)
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def main():
    problemas = []
    suites = load("suites.json")
    tools = load("tools.json")
    extras = load("tools_extras.json")
    out = {"fecha": "2026-12-27", "ejecutado": datetime.now().strftime("%H:%M CDMX")}

    for label, data in (("suites", suites), ("tools", tools), ("tools_extras", extras)):
        if not isinstance(data, list):
            problemas.append(f"{label}: no es lista")
            continue
        ids = [x.get("id") for x in data if isinstance(x, dict)]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            problemas.append(f"{label}: ids duplicados {dupes[:10]}")
        faltan = [i for i in ids if not isinstance(i, str) or not i.strip()]
        if faltan:
            problemas.append(f"{label}: {len(faltan)} entries sin id válido")

    tool_ids = {x.get("id") for x in tools if isinstance(x, dict) and x.get("id")}
    extra_ids = {x.get("id") for x in extras if isinstance(x, dict) and x.get("id")}
    out["suites"] = len(suites)
    out["tools"] = len(tools)
    out["tools_extras"] = len(extras)

    ref_huerfanas = []
    for s in suites:
        if not isinstance(s, dict):
            continue
        for t in s.get("tools") or []:
            if t not in tool_ids and t not in extra_ids:
                ref_huerfanas.append((s.get("id"), t))
    out["herramientas_huerfanas"] = ref_huerfanas
    if ref_huerfanas:
        problemas.append(f"suites referencian tools inexistentes: {ref_huerfanas[:10]}")

    # compatibilidad declarada: toda tool de una suite debe declararla en compatibilidad.
    # Las herramientas base (nivel "base") y Core (nivel "core") son globales por diseño:
    # no necesitan listar en compatibilidad cada suite donde se usan por defecto.
    GLOBALES = {"core", "base"}
    sin_compat = []
    for s in suites:
        if not isinstance(s, dict):
            continue
        for t in s.get("tools") or []:
            tool = next((x for x in tools if isinstance(x, dict) and x.get("id") == t), None)
            if tool is None:
                continue
            comp = tool.get("compatibilidad") or []
            if s.get("id") not in comp and tool.get("nivel") not in GLOBALES:
                sin_compat.append((s.get("id"), t))
    out["compatibilidad_no_declarada"] = sin_compat
    if sin_compat:
        problemas.append(f"compatibilidad no declarada en {len(sin_compat)} casos (incluidos core si aplica)")

    # duplicados por nombre en tools
    nombres = {}
    for x in tools + extras:
        if isinstance(x, dict) and x.get("nombre"):
            nombres.setdefault(x["nombre"].strip().lower(), []).append(x.get("id"))
    dupes_nombre = {k: v for k, v in nombres.items() if len(v) > 1}
    out["tools_nombre_duplicado"] = dupes_nombre
    if dupes_nombre:
        problemas.append(f"tools con nombre duplicado: {list(dupes_nombre)[:5]}")

    out["problemas"] = problemas
    out["ok"] = not problemas
    path = os.path.join(ROOT, "data/backup/verificacion_datos_271227_html.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())