"""Adds a city to data/listings.json from a research file's PASS table.

python import_city.py <slug> "<Name>" "<Core area name>" "<core city 1>,<core city 2>" "<Rest area name>" research/<file>.md
Rows whose city is in the core list go in the core area, the rest in the rest area.
"""
import json, re, sys, pathlib

slug, name, core_area, core_cities, rest_area, src = sys.argv[1:7]
core = {c.strip().lower() for c in core_cities.split(",") if c.strip()}
NICHE = [("dental", "Dental"), ("dentist", "Dental"), ("medical", "Healthcare"), ("health", "Healthcare"), ("law", "Law firms"),
         ("legal", "Law firms"), ("real estate", "Real estate"), ("realtor", "Real estate"), ("restaurant", "Restaurants"),
         ("hvac", "Home services"), ("plumb", "Home services"), ("home service", "Home services"), ("trades", "Home services"),
         ("contractor", "Construction"), ("construction", "Construction"), ("accounting", "Accounting"), ("cpa", "Accounting"),
         ("finance", "Finance"), ("financial", "Finance"), ("insurance", "Insurance"), ("retail", "Retail"), ("e-commerce", "E-commerce"),
         ("ecommerce", "E-commerce"), ("nonprofit", "Nonprofits"), ("manufactur", "Manufacturing"), ("professional service", "Professional services"),
         ("small business", "Small business"), ("smb", "Small business"), ("service business", "Small business"), ("marketing", "Marketing"),
         ("fitness", "Fitness"), ("education", "Education"), ("hospitality", "Hospitality"), ("logistics", "Logistics"), ("saas", "SaaS")]


def niches(text):
    t, out = text.lower(), []
    for key, label in NICHE:
        if key in t and label not in out:
            out.append(label)
    return out[:3]


text = pathlib.Path(src).read_text(encoding="utf-8")
body = re.split(r"\n## Rej", text, 1)[0]
raw = []
for line in body.splitlines():  # table format
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if len(cells) >= 7 and cells[0].isdigit():
        raw.append(cells[1:7])
for m in re.finditer(r"\n### \d+\.\s*(.+?)\n(.*?)(?=\n### |\n## |\Z)", body, re.S):  # section format
    f = dict(re.findall(r"- ([A-Za-z ]+?):\s*(.+)", m.group(2)))
    raw.append([m.group(1).strip(), f.get("Person", ""), f.get("City", ""), f.get("What they do", ""), f.get("Who they serve", ""), f.get("Website", "")])
rows = []
for business, person, city, what, serves, link in raw:
    person = re.sub(r"\s*\(.*?\)", "", person).strip()
    person = "" if person.lower() in {"", "not named", "n/a", "-", "not shown"} or person.startswith("(") else person
    city = re.sub(r",\s*[A-Z]{2}$", "", re.sub(r"\s*\(.*?\)", "", city)).strip()
    url = link.split()[0].strip("/") if link else ""
    url = url if url.startswith("http") else "https://" + url
    rows.append({"area": name, "business": re.sub(r"\s*\(.*?\)", "", business).strip(), "person": person,
                 "what": what.rstrip("."), "serves": niches(serves), "city": city, "url": url, "verified": False})

db_path = pathlib.Path("data/listings.json")
db = json.loads(db_path.read_text(encoding="utf-8"))
db["cities"] = [c for c in db["cities"] if c["slug"] != slug]
areas = [name]  # one A-to-Z list per metro (Raj 10/16)
db["cities"].append({"slug": slug, "name": name, "areas": areas, "checked": "2026-10-16", "listings": rows})
db_path.write_text(json.dumps(db, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
print(f"{name}: {len(rows)} listings, areas {areas}")
for r in rows:
    print(" ", r["business"], "|", r["person"] or "-", "|", r["city"], "|", r["what"], "|", r["serves"])
