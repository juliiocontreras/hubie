#!/usr/bin/env python3
"""Inventario y consistencia del catálogo vigente assets/catalog.json (v3)."""
import json, sys
from pathlib import Path

ROOT = Path(r"C:/Users/julii/hubie")
CAT = ROOT / "assets" / "catalog.json"

def key(x):
    return str(x.get("id") or x.get("slug") or x.get("name") or "")

def main():
    c = json.loads(CAT.read_text(encoding="utf-8-sig"))
    suites = c.get("suites") or []
    tools = c.get("tools") or []
    extras = c.get("extras") or []
    tool_ids = {key(t) for t in tools if isinstance(t, dict)}
    suite_ids = {key(s) for s in suites if isinstance(s, dict)}
    print(f"version={c.get('version')} suites={len(suites)} tools={len(tools)} extras={len(extras)} rules={len(c.get('rules') or [])}")
    meta = {k: v for k, v in c.items() if k not in ("suites", "tools", "extras", "rules")}
    print(f"metadatos={meta}")
    print("\nSUITES:")
    for s in suites:
        if not isinstance(s, dict):
            continue
        refs = []
        for k, v in s.items():
            if "tool" in k.lower():
                refs = v if isinstance(v, list) else ([v] if v is not None else [])
                break
        print(f"  {key(s):8} | {s.get('name') or s.get('slug') or ''} | tools={len(refs)}")
    print("\nTOOLS (id | nombre):")
    for t in tools:
        if isinstance(t, dict):
            print(f"  {key(t):8} | {t.get('name') or t.get('label') or ''}")
    # referencias suite->tool
    errores = []
    for s in suites:
        if not isinstance(s, dict):
            continue
        for k, v in s.items():
            if "tool" in k.lower():
                refs = v if isinstance(v, list) else ([v] if v is not None else [])
                for r in refs:
                    if r is not None and str(r) not in tool_ids:
                        errores.append(f"suite {key(s)} -> tool inexistente {k}={r}")
    # duplicados
    for nombre, lista in (("suites", suites), ("tools", tools), ("extras", extras)):
        vals = [key(x) for x in lista if isinstance(x, dict)]
        dups = sorted({v for v in vals if vals.count(v) > 1})
        if dups:
            errores.append(f"{nombre} duplicados: {dups}")
    print(f"\nerrores de referencia/duplicado: {len(errores)}")
    for e in errores:
        print("ERROR:", e)
    print("RESULTADO:", "OK" if not errores else "REVISAR")
    return 0 if not errores else 1

if __name__ == "__main__":
    sys.exit(main())