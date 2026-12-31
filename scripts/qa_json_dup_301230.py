import os, json

ROOT = r"C:\Users\julii\hubie"
SKIP = {"node_modules", ".git", "__pycache__", ".pytest_cache"}
def dup_hook(pairs):
    seen=set(); dups=[]
    for k,v in pairs:
        if k in seen: dups.append(k)
        seen.add(k)
    return dups, dict(pairs)

bad=0; total=0
for dp,dn,fn in os.walk(ROOT):
    dn[:]=[d for d in dn if d not in SKIP]
    for f in fn:
        if not f.endswith(".json"): continue
        p=os.path.join(dp,f); rel=os.path.relpath(p,ROOT)
        total+=1
        try:
            with open(p,encoding="utf-8") as fh:
                obj=json.load(fh, object_pairs_hook=lambda pairs: (dup_hook(pairs), dict(pairs)))
            # object_pairs_hook returns tuple for every object; unwrap recursively is complex.
            # Simpler: detect duplicates with a custom recursive scanner below.
        except Exception as e:
            print("JSON_INVALIDO", rel, e); bad+=1

# Duplicate-key detection via parse with object_pairs_hook collecting dups globally
def check(path):
    dups=[]
    def hook(pairs):
        seen=set()
        for k,_ in pairs:
            if k in seen: dups.append(k)
            seen.add(k)
        return dict(pairs)
    with open(path,encoding="utf-8") as fh:
        json.load(fh, object_pairs_hook=hook)
    return dups

bad2=0
for dp,dn,fn in os.walk(ROOT):
    dn[:]=[d for d in dn if d not in SKIP]
    for f in fn:
        if not f.endswith(".json"): continue
        p=os.path.join(dp,f); rel=os.path.relpath(p,ROOT)
        try:
            d=check(p)
        except Exception as e:
            print("JSON_INVALIDO", rel, e); bad2+=1; continue
        if d:
            print("CLAVES_DUPLICADAS", rel, d[:5]); bad2+=1
print(f"JSON revisados: {total}; problemas (invalidos/duplicados): {bad2}")