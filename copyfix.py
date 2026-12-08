"""Plain-English rewrites of 'what' lines, applied after import. Meaning stays the same as the source."""
import json, sys, pathlib
FIX = {
"AI automation for sales, marketing, ops":"AI automation for sales and marketing",
"AI automation for inbox, follow-up, proposals":"AI for email, follow-ups and proposals",
"AI audits, training, governance, custom builds":"AI audits, training and custom builds",
"Connects website, booking, CRM into one system":"Links your website, booking and CRM",
"AI receptionists, chatbots, workflow automation":"AI receptionists, chatbots and automation",
"Voice agents, chatbots, automation, CRM setup":"AI phone agents, chatbots and CRM setup",
"Enterprise AI consulting for regulated businesses":"AI consulting for regulated businesses",
"AI consultant who builds, not just advises":"AI consulting and custom builds",
"AI automation, chatbots, agents, custom dev":"AI automation, chatbots and custom software",
}
FIX.update(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
p = pathlib.Path("data/listings.json"); db = json.loads(p.read_text(encoding="utf-8")); n = 0
for c in db["cities"]:
    for l in c["listings"]:
        if l["what"] in FIX: l["what"] = FIX[l["what"]]; n += 1
p.write_text(json.dumps(db, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n"); print("fixed", n)
