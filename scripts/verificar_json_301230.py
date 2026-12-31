import json, os, sys

ROOT = "C:/Users/julii/hubie"
bad = []
ok = 0
total = 0

for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in ("node_modules", ".git", "__pycache__", ".pytest_cache")]
    for f in filenames:
        if not f.endswith(".json"):
            continue
        p = os.path.join(dirpath, f)
        total += 1
        try:
            with open(p, encoding="utf-8") as fh:
                json.load(fh)
            ok += 1
        except Exception as e:
            bad.append((p, str(e)[:200]))

print(f"JSON validos: {ok} / totales: {total}")
for p, e in bad:
    print("ERROR_JSON", p, "|", e)
print("RESULTADO:", "OK" if not bad else f"{len(bad)} errores")