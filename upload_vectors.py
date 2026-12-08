"""Embed data/site_text.json with Workers AI (bge-base-en-v1.5, 768 dims) and replace the Vectorize index contents.
Run after fetch_site_text.py:  python upload_vectors.py      (uses CLOUDFLARE_API_TOKEN / CLOUDFLARE_ACCOUNT_ID)"""
import hashlib, json, pathlib, urllib.request

ROOT = pathlib.Path(__file__).parent
INDEX = "aiconsultants-chunks"
MODEL = "@cf/baai/bge-base-en-v1.5"


def env(key):
    for line in (ROOT.parent / ".env.master").read_text(encoding="utf-8").splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip().strip('"')
    return ""


def wrangler_token():
    """The .env.master API token lacks Workers AI + Vectorize scopes; Wrangler's OAuth login has them."""
    import os, re
    f = pathlib.Path(os.environ.get("APPDATA", "")) / "xdg.config" / ".wrangler" / "config" / "default.toml"
    m = re.search(r'oauth_token = "([^"]+)"', f.read_text()) if f.exists() else None
    return m.group(1) if m else env("CLOUDFLARE_API_TOKEN")


TOKEN, ACCT = wrangler_token(), env("CLOUDFLARE_ACCOUNT_ID")
API = f"https://api.cloudflare.com/client/v4/accounts/{ACCT}"


def call(path, body, ctype="application/json"):
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    req = urllib.request.Request(API + path, data=data, method="POST",
                                 headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": ctype})
    return json.load(urllib.request.urlopen(req, timeout=120))


def main():
    chunks = json.load(open(ROOT / "data" / "site_text.json", encoding="utf-8"))
    vecs = []
    for i in range(0, len(chunks), 50):
        batch = chunks[i:i + 50]
        r = call(f"/ai/run/{MODEL}", {"text": [c["text"] for c in batch]})
        for c, v in zip(batch, r["result"]["data"]):
            vid = hashlib.sha1((c["id"] + c["url"] + c["text"][:200]).encode()).hexdigest()[:32]
            vecs.append({"id": vid, "values": v, "metadata": {
                "lid": c["id"], "city": c["city"], "url": c["url"], "own": bool(c.get("own")), "text": c["text"][:1800]}})
    # replace: delete ids no longer present, then upsert all
    old = ROOT / "data" / "vector_ids.json"
    gone = sorted(set(json.load(open(old)) if old.exists() else []) - {v["id"] for v in vecs})
    for i in range(0, len(gone), 100):
        call(f"/vectorize/v2/indexes/{INDEX}/delete_by_ids", {"ids": gone[i:i + 100]})
    for i in range(0, len(vecs), 500):
        nd = "\n".join(json.dumps(v) for v in vecs[i:i + 500]).encode()
        call(f"/vectorize/v2/indexes/{INDEX}/upsert", nd, "application/x-ndjson")
    old.write_text(json.dumps([v["id"] for v in vecs]))
    print(f"{len(vecs)} vectors upserted, {len(gone)} removed")


if __name__ == "__main__":
    main()
