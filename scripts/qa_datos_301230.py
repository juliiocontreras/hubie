import json, os, sys

ROOT = r"C:/Users/julii/hubie"

def load(p):
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)

def summarize_catalog(path):
    d = load(path)
    print("==", os.path.relpath(path, ROOT), "==")
    print("version:", d.get("version"), "complete:", d.get("complete"), "currency:", d.get("currency"))
    suites = d.get("suites", [])
    tools = d.get("tools", [])
    print("suites:", len(suites), "tools:", len(tools))
    tool_ids = {t.get("id") for t in tools}
    print("tool ids duplicados:", len(tool_ids) != len(tools))
    for s in suites:
        refs = []
        for key in ("tools", "tool_ids", "toolIds"):
            v = s.get(key)
            if isinstance(v, list):
                for r in v:
                    refs.append(r.get("id") if isinstance(r, dict) else r)
        missing = [r for r in refs if r and r not in tool_ids]
        print(f"  {s.get('id')} | {s.get('name')} | tools={len(refs)} faltantes={len(missing)}" + (f" -> {missing[:5]}" if missing else ""))
        extras = s.get("extras", [])
        if extras:
            print(f"      extras: {len(extras)}")
    return d, tool_ids

def check_legacy(suites_path, tools_path, extras_path=None):
    print("\n== datos legados: referencias suites -> tools ==")
    suites = load(suites_path)
    tools = load(tools_path)
    extras = load(extras_path) if extras_path and os.path.exists(extras_path) else []
    print("suites.json:", os.path.basename(os.path.dirname(suites_path)), len(suites), "entidades")
    print("tools.json:", len(tools), "entidades", "| tools_extras:", len(extras), "entidades")
    if isinstance(suites, dict):
        suites = suites.get("suites", suites.get("data", []))
    if isinstance(tools, dict):
        tools = tools.get("tools", tools.get("data", []))
    if isinstance(extras, dict):
        extras = extras.get("tools", extras.get("data", []))
    tool_ids = {t.get("id") for t in tools if isinstance(t, dict)}
    tool_ids |= {t.get("id") for t in extras if isinstance(t, dict)}
    print("ids tools:", len({t.get('id') for t in tools if isinstance(t, dict)}), "ids extras:", len({t.get('id') for t in extras if isinstance(t, dict)}), "union:", len(tool_ids))
    missing = []
    total_refs = 0
    for s in suites if isinstance(suites, list) else []:
        if not isinstance(s, dict):
            continue
        for key in ("tools", "tool_ids", "toolIds"):
            for r in s.get(key, []) or []:
                total_refs += 1
                rid = r.get("id") if isinstance(r, dict) else r
                if rid and rid not in tool_ids:
                    missing.append((s.get("id"), rid))
    print("referencias:", total_refs, "faltantes:", len(missing))
    for m in missing[:20]:
        print("   -", m)
    return len(missing)

def main():
    catalog, tool_ids = summarize_catalog(os.path.join(ROOT, "assets/catalog.json"))
    print("\n== snapshots diarios ==")
    for day in sorted(os.listdir(os.path.join(ROOT, "data/backup"))):
        p = os.path.join(ROOT, "data/backup", day, "suites.json")
        if os.path.exists(p):
            check_legacy(p, os.path.join(ROOT, "data/backup", day, "tools.json"),
                         os.path.join(ROOT, "data/backup", day, "tools_extras.json"))

if __name__ == "__main__":
    main()