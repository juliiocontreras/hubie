import json, os

ROOT = r"C:/Users/julii/hubie"
d = json.load(open(os.path.join(ROOT, "assets/catalog.json"), encoding="utf-8"))
print("keys suite:", list(d["suites"][0].keys()))
print("keys tool:", list(d["tools"][0].keys()))
print("keys extra:", list(d["extras"][0].keys()) if d.get("extras") else None)
print("\nsuite0:", json.dumps(d["suites"][0], ensure_ascii=False)[:600])
print("\ntool0:", json.dumps(d["tools"][0], ensure_ascii=False)[:600])
print("\n¿suiteId en tools?", sum(1 for t in d["tools"] if t.get("suiteId")))
print("¿tools en suites?", sum(1 for s in d["suites"] if s.get("tools")))