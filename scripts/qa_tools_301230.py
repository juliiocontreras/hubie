import json, os

ROOT = r"C:/Users/julii/hubie"
d = json.load(open(os.path.join(ROOT, "assets/catalog.json"), encoding="utf-8"))
for t in d["tools"]:
    if t.get("id") in {"T001","T002","T003","T004","T005","T006","T007","T008","T009","T010","T011","T012","T013"}:
        print(t.get("id"), "|", t.get("name"), "| grupo:", t.get("group"), "| suite:", t.get("suiteId"))