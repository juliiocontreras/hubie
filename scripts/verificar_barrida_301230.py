import os, re, json

ROOT = "C:/Users/julii/hubie"
rep = "C:/Users/julii/hubie/presentaciones/2026-12-30_0135_madre.html"
txt = open(rep, encoding="utf-8").read()
print("LEN", len(txt))
ids = re.findall(r'id=(["\'])([^"\']*)\1', txt)
print("ID_ATTR_RAW", len(ids))
ids2 = [m[1] for m in ids]
print("DUP_IDS", [k for k, v in Counter(ids2).items() if v > 1])
print("SAMPLE", ids2[:8])

bak = os.path.join(ROOT, "data/backup")
tot = 0
bad = 0
for dp, dn, fn in os.walk(bak):
    for f in fn:
        if f.lower().endswith(".json"):
            tot += 1
            try:
                json.load(open(os.path.join(dp, f), encoding="utf-8"))
            except Exception:
                bad += 1
print("BACKUP_JSON", tot, "INVALID", bad)

# E2E check count
out = os.popen("cd /c/Users/julii/hubie && timeout 120 node scripts/qa_madre_views.mjs 2>/dev/null | head -3").read()
print("E2E_HEAD", out.strip()[:120])
