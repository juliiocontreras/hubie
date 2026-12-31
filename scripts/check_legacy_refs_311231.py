#!/usr/bin/env python3
"""Chequeo de consistencias legacy: tools referenciados por suites.json vs tools.json."""
import json, sys
from pathlib import Path

ROOT = Path(r"C:/Users/julii/hubie")
LEG = ROOT / "data" / "backup" / "legados"

def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def items(doc):
    if isinstance(doc, list):
        return doc
    if isinstance(doc, dict):
        for k in ("items", "data", "results"):
            if isinstance(doc.get(k), list):
                return doc[k]
        return list(doc.values())
    return []

def key(x):
    return str(x.get("id") or x.get("slug") or x.get("name") or x.get("tool_id") or "")

def main():
    errores, avisos = [], []
    suites = items(load(LEG / "suites.json"))
    tools = items(load(LEG / "tools.json"))
    extras = items(load(LEG / "tools_extras.json"))
    tool_ids = {key(t) for t in tools + extras if isinstance(t, dict)}
    suite_ids = {key(s) for s in suites if isinstance(s, dict)}
    print(f"suites={len(suites)} tools.json={len(tools)} tools_extras.json={len(extras)} union={len(tool_ids)}")
    print(f"ids suites: {sorted(suite_ids)}")
    print(f"ids tools: {len(tool_ids)}")

    # ¿qué claves usan las suites para referenciar tools?
    refkeys = set()
    for s in suites:
        if isinstance(s, dict):
            for k in s:
                if "tool" in k.lower():
                    refkeys.add(k)
    print("claves de referencia en suites:", sorted(refkeys))

    checked = 0
    for s in suites:
        if not isinstance(s, dict):
            continue
        for k in refkeys:
            v = s.get(k)
            refs = v if isinstance(v, list) else ([v] if v is not None else [])
            for r in refs:
                if r is None:
                    continue
                rid = str(r)
                checked += 1
                if rid not in tool_ids:
                    errores.append(f"suite '{key(s)}' referencia tool inexistente en tools.json: {k}={rid}")
    # tools -> suite_id
    checked2 = 0
    for t in tools:
        if not isinstance(t, dict):
            continue
        sid = t.get("suite_id") or t.get("suiteId")
        if sid is not None:
            checked2 += 1
            if str(sid) not in suite_ids:
                avisos.append(f"tool '{key(t)}' tiene suite_id inexistente: {sid}")
    print(f"refs suite->tool verificadas: {checked}; refs tool->suite: {checked2}")
    print(f"errores={len(errores)} avisos={len(avisos)}")
    for e in errores:
        print("ERROR:", e)
    for a in avisos:
        print("AVISO:", a)
    # Catálogo vigente: suites -> tools existan en tools del catálogo
    cat = load(ROOT / "assets" / "catalog.json")
    cat_suites = cat.get("suites") or []
    cat_tools = cat.get("tools") or []
    cat_tool_ids = {key(t) for t in cat_tools if isinstance(t, dict)}
    cat_errors = []
    for s in cat_suites:
        if not isinstance(s, dict):
            continue
        for k, v in s.items():
            if "tool" in k.lower():
                refs = v if isinstance(v, list) else ([v] if v is not None else [])
                for r in refs:
                    if r is not None and str(r) not in cat_tool_ids:
                        cat_errors.append(f"catálogo suite '{key(s)}' tool inexistente: {k}={r}")
    print(f"catálogo vigente: suites={len(cat_suites)} tools={len(cat_tools)} errores={len(cat_errors)}")
    for e in cat_errors:
        print("ERROR CATÁLOGO:", e)
    ok = not errores and not cat_errors
    print("RESULTADO:", "OK" if ok else "REVISAR")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())