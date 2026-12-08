"""Short, plain display text for proof and price. Facts unchanged; long or jargon lines shortened or dropped."""
import json, pathlib
P = {  # business: (proof or None to drop, price or None to drop, keep-as-is if key missing)
"AI Edge Consulting": ("Green Bee Life: radio show research cut to 30 minutes", None),
"Breakwater Digital": (None, "$500 audit"),
"Roving Leads": (None, "From $99"),
"Blumberg & Lane": ("Built Evenstar Care, software for care providers", None),
"Bushe": ("Clients include Adobe and Lyft", None),
"Heed AI Solutions": ("Food importer: 62.5 hours a week saved", "From $399"),
"Strategence AI": (None, "From $3,000"),
"Apexia Global": (None, None),
"Ashar Advisory": (None, "$1,800 for the first ten businesses"),
"SafeLab AI Engineering": ("Home care agency: scheduling time cut 87%", None),
"CognitoStream.AI": ("Saved a services firm $250,000 with Copilot", None),
"Swavve": ("Clients: KCB Plumbing, Culture OC", None),
"Stack Consulting AI": ("Fix It San Clemente: 40% more appointments", "Websites from $3,000"),
"Built to Spec AI": ("Urban Design Landscape: bids in minutes, not days", "$5,000 to $150,000+"),
"Dorian Media Group": ("Built Palm Springs Surf Club's AI receptionist", "$997, done in 5 business days"),
"OCImagine": ("Built TicketBaba's ticketing app", None),
"Zonca AI Consulting": ("Automation for the Italian School of San Diego", None),
"AI Upside Group": (None, "From $500"), "San Diego AI Consultant": (None, "From $4,500"),
"Applied Intelligence": (None, "From $500"), "San Diego AI Help": (None, "$473 a month"),
"Carlsbad AI": ("Built OMBAC Rugby's website", "From $299"),
"IndustrialAX": ("Built JurisCase, an AI legal platform", None),
"Eloré Consulting": ("Suntyx: \"Work that took days now takes minutes\"", "Workshops from $1,000"),
"Mi Assist AI": ("Shopify brand owner: saves 15 hours a week", None),
"Miami Cyber": ("Video testimonial from Miller Holding", None),
"Authority AI": ("Client: Jess Electric", None),
"1mpact Technology Consulting": ("Built AI dashboards for Bravo Commercial", None),
"AI-Powered Consulting": ("Legal Knights: 1,200 hours saved a year", "From $5,000"),
"DFW AI": ("Showed a roofer why one job ran $11,200 over", None),
"CelesteTek": ("Kaiser Family Foundation: cut $30K a year in costs", None),
"Dallas AI Company": (None, None),
"Cloud 33and3": ("Law firm: 70 new consultations in 40 days", None),
"Jade Levitt Consulting": ("Nurture Neuroscience: 15-20 hours saved a week", None),
"AlphaFlow Consulting": ("Moved 1,071 client records for a transport company", None),
"Nextera Consulting": ("Psychotherapy client: project done in 2 weeks", None),
"Explained Consulting": ("Grout Medic: AI answered 400+ calls, booked 200 jobs", "$995 a month"),
"Expert Management Group": ("Schaumburg MarketPlace: 60% faster replies", "Plans from $49 a month"),
"Dooder Digital": ("Wealth firm: compliance work cut from 26 to 2.8 hours", None),
"Chicago AI": (None, None),
"Syntora": (None, None),
"Simple4u": ("World Spa, Brooklyn: about 130,000 visits a month", "$3,000 setup, $1,200 a month"),
"SP AI Consultancy": ("Testimonial from a Wedbush Securities client", None),
"AIthical.Pro": (None, None),
"The AI Guy From LI": ("The Art of Epoxy: rebuilt site, 94 pages", "From $999"),
"TZDesignstudio": ("Flawless Masonry: one page replaced 3 calls a day", None),
"Logic AI Studio": ("Suffolk County roofer: stopped losing 30% of leads", None),
"AI Consulting NYC": (None, "From $1,000"),
"Skip Busywork": (None, "$50 an hour"), "RAM AI": (None, "$297 a month"), "Digismart": (None, "From $950"),
"Pisano Designer": (None, "From $750"), "HiVergent AI": (None, "$497 a month"), "Clarion Solutions": (None, "$1,500 a month"),
}
p = pathlib.Path("data/listings.json"); db = json.loads(p.read_text(encoding="utf-8"))
for c in db["cities"]:
    for l in c["listings"]:
        if l["business"] in P:
            pf, pr = P[l["business"]]
            l["proof"] = [pf] if pf else []
            l["price"] = pr or ""
p.write_text(json.dumps(db, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n"); print("ok")
