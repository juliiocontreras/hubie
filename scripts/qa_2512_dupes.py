import json, os
p = "C:/Users/julii/hubie/data/backup/2026-12-25"
for f in ["tools.json", "tools_extras.json", "suites.json"]:
    d = json.load(open(os.path.join(p, f), encoding="utf-8"))
    ids = [r.get("id") for r in d]
    print(f, "items", len(d), "duplicados", sorted({i for i in ids if ids.count(i) > 1}) or "0")
    print("  campos:", sorted({k for r in d for k in r}))