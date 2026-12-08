"""Per-listing cleanup after import: python fixrows.py <slug> '<json {business: {field: value}}>'"""
import json, sys, pathlib
slug, fixes = sys.argv[1], json.loads(sys.argv[2])
p = pathlib.Path("data/listings.json"); db = json.loads(p.read_text(encoding="utf-8"))
c = next(c for c in db["cities"] if c["slug"] == slug)
for l in c["listings"]:
    for k, v in fixes.get(l["business"], {}).items(): l[k] = v
p.write_text(json.dumps(db, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
for l in c["listings"]: print(l["area"], "|", l["business"], "|", l["person"], "|", l["city"], "|", l["what"])
