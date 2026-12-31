import importlib.util

spec = importlib.util.spec_from_file_location("ppa", r"C:/Users/julii/hubie/scripts/qa_ppa_281228.py")
ppa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ppa)

h = ppa.html_checks()
print("html_files:", h["html_files"])
for f, dup in h["duplicate_ids"].items():
    print("\n", f)
    for k, v in dup.items():
        print("   id=", k, "x", v)