import json
cat = json.load(open(r"C:/Users/julii/hubie/assets/catalog.json", encoding="utf-8"))
print("keys:", list(cat.keys()))
print("suites:", len(cat.get("suites", [])), "tools:", len(cat.get("tools", [])), "extras:", len(cat.get("extras", [])))
s = cat.get("suites", [{}])[0]
print("suite keys:", list(s.keys()))
print("sample suite:", json.dumps(s, ensure_ascii=False)[:600])
t = cat.get("tools", [{}])[0]
print("tool keys:", list(t.keys()))
print("sample tool:", json.dumps(t, ensure_ascii=False)[:400])
# ¿algún suite tiene alguna clave relacionada con tools?
claves = set()
for s in cat.get("suites", []):
    claves.update(s.keys())
print("todas las claves de suite:", sorted(claves))