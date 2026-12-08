L=[("South Bay",[("Roving Leads","AI setup and training for small shops","Redondo Beach","https://rovingleads.com"),
("AI Edge Consulting","AI training and automation","El Segundo","https://aiedgeconsult.com"),
("Breakwater Digital","AI automation and AI search","Redondo Beach","https://breakwaterdigital.co")]),
("Rest of LA",[("Blumberg & Lane","AI systems, websites and marketing","Los Angeles","https://blumberglane.com"),
("Bushe","Automations for leads, inboxes and documents","Los Angeles","https://bushe.co"),
("Heed AI Solutions","AI consulting for 25 to 250 person firms","Woodland Hills","https://heedaisolutions.com"),
("Pasadena AI Lady","AI workflows for small businesses","Pasadena","https://pasadenaailady.com"),
("Strategence AI","AI strategy and automation","Los Angeles","https://www.strategenceai.com")])]
CSS={
"A":""":root{--bg:#F7F4EE;--ink:#1A1A1A;--mut:#6b675f;--acc:#D9772A;--rule:#DEDAD0}
body{background:var(--bg);color:var(--ink);font-family:Inter,system-ui,sans-serif}
h1{font-weight:800;font-size:26px;letter-spacing:-.02em;text-transform:uppercase}
.sec{color:var(--acc);font:700 12px/1 Inter;letter-spacing:.14em;text-transform:uppercase;padding:14px 0 6px;border-bottom:2px solid var(--ink)}
.row{grid-template-columns:28px 1fr auto}.n{display:block;font:500 13px/1.3 ui-monospace,Menlo,monospace;color:var(--mut);padding-top:2px}
.c{color:var(--acc);font:700 11px/1.3 Inter;letter-spacing:.08em;text-transform:uppercase;text-align:right;max-width:84px}""",
"B":""":root{--bg:#fff;--ink:#000;--mut:#8A8A8E;--acc:#0A66FF;--rule:#e5e5ea}
body{background:var(--bg);color:var(--ink);font-family:-apple-system,system-ui,Inter,sans-serif}
h1{font-weight:700;font-size:30px;letter-spacing:-.02em}
.sec{color:var(--mut);font:600 13px/1 system-ui;padding:16px 0 6px;background:#f2f2f7;margin:0 -16px;padding-left:16px;text-transform:uppercase;letter-spacing:.04em}
.row{grid-template-columns:36px 1fr auto}.av{display:grid;place-items:center;width:34px;height:34px;border-radius:50%;background:#e9eefb;color:#0A66FF;font:600 14px system-ui}
.row{border-bottom:none;box-shadow:inset 50px -1px 0 #fff,inset 0 -1px 0 var(--rule)}
.c{color:var(--mut);font-size:13px;text-align:right;max-width:90px}.c:after{content:" ›";color:#c7c7cc;font-size:18px}""",
"C":""":root{--bg:#15181C;--ink:#F2EFE9;--mut:#B08D57;--acc:#B08D57;--rule:#3a3428}
body{background:var(--bg);color:var(--ink);font-family:Inter,system-ui,sans-serif}
h1{font:400 30px/1.05 "DM Serif Display",Georgia,serif;letter-spacing:.01em}
.top{border:1px solid var(--acc);padding:14px;text-align:center;margin-bottom:8px}
.sec{color:var(--acc);font:600 11px/1 Inter;letter-spacing:.22em;text-transform:uppercase;padding:14px 0 6px;text-align:center}
.row{grid-template-columns:1fr auto;border-top:1px solid var(--rule);border-bottom:none}
.b{font-weight:600;letter-spacing:.1em;text-transform:uppercase;font-size:15px}.d{color:#cdb68a}
.c{color:var(--acc);font:600 10px/1.3 Inter;letter-spacing:.12em;text-transform:uppercase;text-align:right;max-width:80px}"""}
BASE="""@font-face{font-family:"DM Serif Display";src:url(../public/fonts/dm-serif-display-400.woff2)}@font-face{font-family:Inter;src:url(../public/fonts/inter-latin.woff2);font-weight:100 900}
*{box-sizing:border-box}body{margin:0}.w{max-width:560px;margin:0 auto;padding:12px 16px 32px}
h1{margin:4px 0 2px}.meta{font-size:13px;color:var(--mut);margin:0 0 4px}
.row{display:grid;gap:10px;align-items:start;padding:10px 0;border-bottom:1px solid var(--rule);color:inherit;text-decoration:none;min-height:56px}
.n,.av{display:none}.b{display:block;font-size:17px;font-weight:700;line-height:1.25}.d{display:block;font-size:14px;color:var(--mut);line-height:1.3;margin-top:2px}
.foot{margin-top:18px;font-size:14px;line-height:1.5;color:var(--mut)}.foot a{color:inherit}"""
for k,css in CSS.items():
    rows="";i=0
    for sec,items in L:
        rows+=f'<div class="sec">{sec}</div>'
        for b,d,c,u in items:
            i+=1; rows+=f'<a class="row" href="{u}"><span class="n">{i:02d}</span><span class="av">{b[0]}</span><span><span class="b">{b}</span><span class="d">{d}</span></span><span class="c">{c}</span></a>'
    html=f'<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>{BASE}{css}</style></head><body><div class="w"><div class="top"><h1>Los Angeles AI Consultants</h1><p class="meta">8 listed · Updated Oct 16, 2026</p></div>{rows}<p class="foot">Is this you, or want on the list? <a href="mailto:raj@withmagic.ai">Message Raj</a>. Free. No ranking, no paid spots.</p></div></body></html>'
    open(f"{k}.html","w",encoding="utf-8").write(html)
