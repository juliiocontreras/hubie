import json, os, collections

ROOT = r"C:/Users/julii/hubie"
d = json.load(open(os.path.join(ROOT, "assets/catalog.json"), encoding="utf-8"))
print("keys:", list(d.keys()))
print("complete:", d.get("complete"), "version:", d.get("version"))
print("\n-- sample suite --")
print(json.dumps(d["suites"][0], ensure_ascii=False, indent=1)[:1200])
print("\n-- sample tool --")
print(json.dumps(d["tools"][0], ensure_ascii=False, indent=1)[:800])
print("\n-- extras sample --")
print(json.dumps(d.get("extras", [])[:1], ensure_ascii=False, indent=1)[:600])

# ¿dónde están las asignaciones?
tool_ids = {t.get("id") for t in d["tools"]}
suites_with = 0
for s in d["suites"]:
    for key in ("tools", "tool_ids", "toolIds", "tool_ids_list"):
        if isinstance(s.get(key), list) and s[key]:
            suites_with += 1
print("\nsuites con lista de tools:", suites_with, "de", len(d["suites"]))

# asignación por tool
by_suite = collections.defaultdict(set)
for t in d["tools"]:
    for key in ("suiteId", "suite_id", "suite"):
        if key in t and t[key]:
            by_suite[t[key]].add(t.get("id"))
print("\ntools por suite (por suiteId):")
for s in d["suites"]:
    print(" ", s.get("id"), s.get("name"), "->", len(by_suite.get(s.get("id"), set())))
print("\nsuiteIds referenciados que no existen:", sorted({t.get("suiteId") for t in d["tools"] if t.get("suiteId") and t.get("suiteId") not in {s.get("id") for s in d["suites"]}}))