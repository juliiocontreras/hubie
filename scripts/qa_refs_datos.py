#!/usr/bin/env python3
"""QA datos: JSON validos y referencias suites -> tools en data/backup (vigente y legados)."""
import json, os, sys

ROOT = "C:/Users/julii/hubie"
DIRS = [os.path.join(ROOT, "data", "backup", "2026-12-25"),
        os.path.join(ROOT, "data", "backup", "legados")]
REPORT = os.path.join(ROOT, "data", "backup", "qa_refs.json")


def load(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def rows(d):
    """Devuelve lista de filas de un JSON, aceptando listas o claves comunes."""
    if isinstance(d, list):
        return d
    if isinstance(d, dict):
        for k in ("items", "data", "entries", "records", "tools", "suites",
                  "extras", "services", "insumos", "reglas"):
            if isinstance(d.get(k), list):
                return d[k]
    return []


def ids(rows_list, key="id"):
    return {r.get(key) for r in rows_list if isinstance(r, dict) and r.get(key)}


def tool_refs(d):
    """Extrae ids de herramientas referenciadas en un suites.json."""
    found = set()

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                kl = k.lower()
                if kl in ("toolid", "tool_ids", "toolids", "tools", "tool"):
                    if isinstance(v, list):
                        for x in v:
                            if isinstance(x, dict) and x.get("id"):
                                found.add(str(x["id"]))
                            elif isinstance(x, str):
                                found.add(x)
                    elif isinstance(v, str):
                        found.add(v)
                else:
                    walk(v)
        elif isinstance(o, list):
            for x in o:
                walk(x)

    walk(d)
    return found


def main():
    problemas, info = [], {}
    for d in DIRS:
        if not os.path.isdir(d):
            problemas.append("falta directorio: %s" % d)
            continue
        for f in sorted(os.listdir(d)):
            if not f.endswith(".json"):
                continue
            p = os.path.join(d, f)
            try:
                obj = load(p)
            except Exception as e:
                problemas.append("JSON invalido %s: %s" % (f, e))
                continue
            info[f] = type(obj).__name__
            if f.endswith("suites.json"):
                suites = rows(obj)
                tools = []
                for nombre in ("tools.json", "tools_extras.json"):
                    p = os.path.join(d, nombre)
                    if os.path.exists(p):
                        tools.extend(rows(load(p)))
                tids = ids(tools)
                refs = tool_refs(obj)
                orphan = sorted(refs - tids) if refs else []
                info["suites_tools_refs"] = {"suites": len(suites), "refs": len(refs),
                                            "tools": len(tools), "orphans": orphan[:20]}
                if orphan:
                    problemas.append("%s: herramientas referenciadas inexistentes: %s"
                                     % (f, orphan[:20]))
                # duplicados de suites
                ids_s = ids(suites)
                if len(ids_s) != len(suites):
                    problemas.append("%s: ids de suite duplicados" % f)
            if f.endswith("tools.json"):
                tools = rows(obj)
                ids_t = ids(tools)
                if len(ids_t) != len(tools):
                    problemas.append("%s: ids de herramienta duplicados" % f)
    out = {"fecha": "2026-12-25", "info": info, "problemas": problemas,
           "ok": not problemas}
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()