import { neon } from '@neondatabase/serverless';
import { renderBlogList, renderBlogPost, mergeSitemap, mergeLlms, computeRunway, SITE } from './blog.js';

const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { 'content-type': 'application/json' } });
const clip = (v, n) => String(v ?? '').trim().slice(0, n);
const CONSULTANT = ['name', 'business', 'email', 'website', 'city', 'serves', 'what', 'proof'];
const OWNER = ['business', 'city', 'what', 'email'];

async function notify(env, text) {
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID) return;
  await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ chat_id: env.TELEGRAM_CHAT_ID, text, disable_web_page_preview: true }),
  }).catch(() => {});
}

// --- Blog drip (Neon Free, NOT D1 — see blog_schema.sql for why) -----------------
// env.DATABASE_URL is a Worker SECRET (never a wrangler.toml binding, never committed).
// Every function here degrades gracefully when it is unset or the query fails: the
// site must keep working even if the blog database is down or not yet provisioned.

// Public by design (the file IS the key, published at the site root) — see
// AutomationTools/indexnow.js and public/1e9ae93aba622d62e1f8eb92d7eadccb.txt.
const INDEXNOW_KEY = '1e9ae93aba622d62e1f8eb92d7eadccb';
const INDEXNOW_HOST = 'aiconsultants.withmagic.ai';
const INDEXNOW_KEY_LOCATION = `${SITE}/${INDEXNOW_KEY}.txt`;

async function submitIndexNow(env, urls) {
  if (!urls.length) return;
  try {
    await fetch('https://api.indexnow.org/indexnow', {
      method: 'POST', headers: { 'content-type': 'application/json; charset=utf-8' },
      body: JSON.stringify({ host: INDEXNOW_HOST, key: INDEXNOW_KEY, keyLocation: INDEXNOW_KEY_LOCATION, urlList: urls }),
    });
  } catch { /* IndexNow being down must never block publishing */ }
}

/** Every published, due post (publish_at already passed), newest first. [] on any failure. */
async function publishedPosts(env, limit = 500) {
  if (!env.DATABASE_URL) return [];
  try {
    const sql = neon(env.DATABASE_URL);
    return await sql`SELECT slug, title, meta_description, publish_at, updated_at FROM posts
      WHERE status = 'published' AND publish_at <= now() ORDER BY publish_at DESC LIMIT ${limit}`;
  } catch { return []; }
}

/** One post by slug, whatever its status — the route decides whether to show or 404 it. */
async function findPost(env, slug) {
  if (!env.DATABASE_URL) return null;
  try {
    const sql = neon(env.DATABASE_URL);
    const rows = await sql`SELECT * FROM posts WHERE slug = ${slug} LIMIT 1`;
    return rows[0] || null;
  } catch { return null; }
}

async function blogList(req, env) {
  const posts = await publishedPosts(env);
  return new Response(renderBlogList(posts), { headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'public, max-age=300' } });
}

async function blogPostPage(env, slug) {
  const post = await findPost(env, slug);
  if (!post || post.status === 'draft' || new Date(post.publish_at) > new Date()) return new Response('Not found', { status: 404 });
  return new Response(renderBlogPost(post), { headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'public, max-age=300' } });
}

async function sitemapWithBlog(req, env) {
  const base = await env.ASSETS.fetch(new Request(new URL('/sitemap.xml', req.url), req));
  const xml = await base.text();
  const posts = await publishedPosts(env);
  return new Response(mergeSitemap(xml, posts), { headers: { 'content-type': 'application/xml; charset=utf-8', 'cache-control': 'public, max-age=300' } });
}

async function llmsWithBlog(req, env) {
  const base = await env.ASSETS.fetch(new Request(new URL('/llms.txt', req.url), req));
  const txt = await base.text();
  const posts = await publishedPosts(env);
  return new Response(mergeLlms(txt, posts), { headers: { 'content-type': 'text/plain; charset=utf-8', 'cache-control': 'public, max-age=300' } });
}

async function blogRunway(env) {
  if (!env.DATABASE_URL) return { scheduledCount: 0, daysRemaining: 0, level: 'unconfigured', message: 'DATABASE_URL is not set yet.' };
  try {
    const sql = neon(env.DATABASE_URL);
    const rows = await sql`SELECT count(*)::int AS count, max(publish_at) AS maxpub FROM posts WHERE status = 'scheduled'`;
    const r = rows[0] || {};
    return computeRunway(r.count, r.maxpub);
  } catch (e) {
    return { scheduledCount: 0, daysRemaining: 0, level: 'error', message: `runway query failed: ${String(e).slice(0, 200)}` };
  }
}

/** Daily cron: flip due "scheduled" posts to "published", ping IndexNow, warn on low runway. */
async function runDailyCron(env) {
  if (!env.DATABASE_URL) { await notify(env, 'AI Consultants blog cron ran, but DATABASE_URL is not set — nothing to do yet.'); return; }
  try {
    const sql = neon(env.DATABASE_URL);
    const due = await sql`SELECT slug FROM posts WHERE status = 'scheduled' AND publish_at <= now()`;
    if (due.length) {
      await sql`UPDATE posts SET status = 'published', updated_at = now() WHERE status = 'scheduled' AND publish_at <= now()`;
      const urls = due.map((d) => `${SITE}/blog/${d.slug}/`);
      await submitIndexNow(env, urls);
      await notify(env, `AI Consultants blog: published ${due.length} post(s) today — ${due.map((d) => d.slug).join(', ')}. Submitted to IndexNow.`);
    }
    const runway = await blogRunway(env);
    if (runway.message && runway.level !== 'unconfigured') await notify(env, runway.message);
  } catch (e) {
    await notify(env, `AI Consultants blog cron failed: ${String(e).slice(0, 300)}`);
  }
}


// Smart search (spec: docs/SMART_SEARCH_SPEC.md). Quotes only, no generated text. Cost guards: bots skipped,
// 10/min per IP (rate-limit binding), 200/day total (D1 counter). Any failure -> {fallback:true}; the page then
// keeps its free keyword filter.
const STOP = new Set('the and for with that this from your you our are was have has but not can will need want help looking about into what who how get they them their there here just like some more most very'.split(' '));
const MIN_SCORE = 0.55, DAILY_CAP = 200;
function words(q) { return q.toLowerCase().match(/[a-z]{3,}/g)?.filter(w => !STOP.has(w)) || []; }
// Embedding scores sit close together (gibberish ~0.62, real ~0.63), so a match must also share a real word with the question.
const stem = (w) => w.slice(0, w.length >= 6 ? 4 : 5);
function overlap(text, q) { const low = (text || '').toLowerCase(); return words(q).filter(w => low.includes(stem(w))).length; }
function bestQuote(text, q) {
  const words = q.toLowerCase().match(/[a-z]{4,}/g)?.filter(w => !STOP.has(w)) || [];
  const sents = text.split(/(?<=[.!?])\s+/).map(s => s.trim()).filter(s => s.length > 30 && s.length < 400 && s.split(' ').length >= 6 && !/[{}\[\]<>=]|\b\d+ \w+:/.test(s));
  let best = sents[0] || text.slice(0, 200), top = -1;
  for (const s of sents) {
    const low = s.toLowerCase();
    // more of your words first, then a sentence that reads complete (ends with . ! ?) and isn't too long
    const hit = words.reduce((n, w) => n + (low.includes(stem(w)) ? 1 : 0), 0) * 10 + (/[.!?]$/.test(s) ? 3 : 0) + (/^[A-Z0-9"“✓]/.test(s) ? 3 : 0) + (s.length <= 200 ? 1 : 0);
    if (hit > top) { top = hit; best = s; }
  }
  return best.length > 220 ? best.slice(0, 217).replace(/\s+\S*$/, '') + '...' : best;
}

// Home page: if the question names a city, search only that city (Raj 10/20: "real estate Los Angeles" showed Dallas).
const CITY_WORDS = [
  // LA first: "south bay" and "manhattan beach" are LA, and "LA" must not grab La Jolla / La Mesa / La Habra
  ['los-angeles', /\b(los angeles|l\.?a\.?(?!\s*(jolla|mesa|habra|palma|quinta|verne|crescenta|mirada))|dtla|santa monica|pasadena|long beach|hollywood|west hollywood|torrance|south bay|el segundo|redondo beach|hermosa beach|manhattan beach|palos verdes|san pedro|carson|gardena|lomita|inglewood|culver city|beverly hills|venice|marina del rey|westwood|burbank|glendale|woodland hills|sherman oaks|encino|studio city|san fernando valley|calabasas|malibu|santa clarita|whittier|downey)\b/i],
  ['orange-county', /\b(orange county|o\.?c\.?|irvine|anaheim|newport beach|huntington beach|costa mesa|santa ana|brea|san clemente|fullerton|tustin|mission viejo|laguna beach|laguna niguel|lake forest|yorba linda|garden grove|fountain valley|dana point|seal beach|la habra)\b/i],
  ['san-diego', /\b(san diego|sd|carlsbad|la jolla|chula vista|oceanside|escondido|encinitas|del mar|la mesa|el cajon|poway)\b/i],
  ['san-francisco', /\b(san francisco|sf|bay area|oakland|san jose|silicon valley|palo alto|berkeley|milpitas|san rafael|marin|sunnyvale|mountain view|santa clara|fremont|hayward|walnut creek|san mateo|redwood city|cupertino|menlo park|east bay)\b/i],
  ['new-york', /\b(new york|nyc|ny|manhattan(?!\s+beach)|brooklyn|queens|bronx|staten island|long island|wantagh|weehawken|hoboken|jersey city|westchester|white plains|yonkers)\b/i],
  ['chicago', /\b(chicago|chi-?town|naperville|park ridge|schaumburg|evanston|oak park|oak brook|skokie|joliet)\b/i],
  ['dallas', /\b(dallas|fort worth|dfw|plano|frisco|arlington|mckinney|grapevine|irving|garland|richardson|denton|southlake|carrollton|lewisville)\b/i],
  ['austin', /\b(austin|atx|round rock|cedar park|pflugerville|leander)\b/i],
  ['miami', /\b(miami|fort lauderdale|south florida|boca raton|delray beach|cutler bay|palm beach|coral gables|doral|hialeah|aventura|pompano beach)\b/i],
  ['philadelphia', /\b(philadelphia|philly|phl|main line|exton|phoenixville|west chester|warrington|king of prussia|conshohocken|bryn mawr|chester county|bucks county|cherry hill)\b/i],
];
function cityIn(q) { for (const [slug, re] of CITY_WORDS) if (re.test(q)) return slug; return ''; }
// the city words themselves must not count as a match (every LA site says "Los Angeles")
function stripCity(q) { let t = q; for (const [, re] of CITY_WORDS) t = t.replace(new RegExp(re.source, 'gi'), ' '); t = t.replace(/[\s.,!?]+$/, '').replace(/\b(in|near|around|the)\s*$/i, '').replace(/\s+/g, ' ').trim(); return t.length >= 3 ? t : q; }
async function search(req, env, isBot) {
  const fb = (reason) => json({ fallback: true, reason });
  if (isBot) return fb('bot');
  let b = {}; try { b = await req.json(); } catch {}
  const asked = clip(b.q, 200), city = clip(b.city, 40) || cityIn(asked);
  const q = stripCity(asked);
  if (q.length < 3) return fb('short');
  try {
    const ip = req.headers.get('cf-connecting-ip') || 'x';
    if (env.SEARCH_RL && !(await env.SEARCH_RL.limit({ key: ip })).success) return fb('busy');
    const day = new Date().toISOString().slice(0, 10);
    const row = await env.DB.prepare('INSERT INTO search_day (d,n) VALUES (?,1) ON CONFLICT(d) DO UPDATE SET n=n+1 RETURNING n').bind(day).first();
    if ((row?.n || 0) > DAILY_CAP) return fb('limit');
    const M = '@cf/baai/bge-base-en-v1.5';
    let emb, gw = true;
    try { emb = await env.AI.run(M, { text: [q] }, { gateway: { id: 'default' } }); } // AI Gateway: cache + logs
    catch (err) { gw = String(err).slice(0, 160); emb = await env.AI.run(M, { text: [q] }); }                                   // direct if gateway unavailable
    const res = await env.VECTORIZE.query(emb.data[0], { topK: 20, returnMetadata: 'all', ...(city ? { filter: { city } } : {}) });
    const by = new Map();
    for (const m of res.matches || []) {
      const md = m.metadata || {};
      if (m.score < MIN_SCORE || !md.lid || !overlap(md.text, q)) continue;
      const cur = by.get(md.lid);
      if (!cur || m.score > cur.score) by.set(md.lid, { lid: md.lid, city: md.city, score: Math.round(m.score * 1000) / 1000, url: md.url, own: !!md.own, quote: bestQuote(md.text || '', q) });
    }
    const matches = [...by.values()].sort((a, b) => b.score - a.score).slice(0, 5);
    if (env.STATS_KEY && b.debug === env.STATS_KEY) return json({ matches, gw, raw: (res.matches || []).map(m => [Math.round(m.score * 1000) / 1000, m.metadata?.lid, m.metadata?.city]), count: res.count });
    return json({ matches, city });
  } catch (e) {
    return fb('error');
  }
}

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    // 10/17: our own testing never counts. Bots and headless browsers (Playwright QA, crawlers) are dropped;
    // a browser that has opened the stats link carries a nocount cookie and its events are stored as src='qa' (excluded).
    const ua = req.headers.get('user-agent') || '';
    const isBot = /HeadlessChrome|Playwright|bot|crawl|spider|slurp|preview|curl|python|wget|node-fetch|undici/i.test(ua);
    const noCount = /(?:^|;\s*)nocount=1/.test(req.headers.get('cookie') || '');
    if (url.pathname === '/api/nocount') {
      if (!env.STATS_KEY || url.searchParams.get('key') !== env.STATS_KEY) return new Response('Not found', { status: 404 });
      return new Response('This browser is now excluded from the directory stats.', { headers: { 'content-type': 'text/plain', 'set-cookie': 'nocount=1; Path=/; Max-Age=315360000; Secure; SameSite=Lax' } });
    }
    if (url.pathname === '/api/event' && req.method === 'POST') {
      if (isBot) return new Response(null, { status: 204 });
      let b = {}; try { b = await req.json(); } catch {}
      if (noCount) b.src = 'qa';
      const name = clip(b.name, 32);
      if (!/^[a-z_]+$/.test(name)) return new Response(null, { status: 204 });
      let refHost = ''; try { refHost = b.ref ? new URL(b.ref).host : ''; } catch {}
      ctx.waitUntil(env.DB.prepare('INSERT INTO events (ts,name,path,kind,ref,src,country) VALUES (?,?,?,?,?,?,?)')
        .bind(new Date().toISOString(), name, clip(b.path, 120), clip(b.kind, 60), clip(refHost, 120), clip(b.src, 60), req.cf?.country || '').run());
      return new Response(null, { status: 204 });
    }
    if (url.pathname === '/api/search' && req.method === 'POST') return search(req, env, isBot);
    if (url.pathname === '/api/submit' && req.method === 'POST') {
      let b; try { b = await req.json(); } catch { return json({ ok: false }, 400); }
      if (b.company_site) return json({ ok: true }); // honeypot
      const kind = b.kind === 'owner' ? 'owner' : 'consultant';
      const fields = kind === 'owner' ? OWNER : CONSULTANT;
      const rec = {}; for (const f of fields) rec[f] = clip(b[f], f === 'what' ? 400 : 200);
      const missing = fields.filter(f => (f !== 'business' && f !== 'proof') || kind === 'owner').filter(f => !rec[f]);
      if (missing.length || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(rec.email)) return json({ ok: false, missing }, 400);
      if (kind === 'consultant' && b.consent !== 'on') return json({ ok: false, missing: ['consent'] }, 400);
      const now = new Date().toISOString();
      await env.DB.prepare('INSERT INTO submissions (ts,kind,data,src,country,status) VALUES (?,?,?,?,?,?)')
        .bind(now, kind, JSON.stringify(rec), clip(b.src, 60), req.cf?.country || '', 'new').run();
      await env.DB.prepare('INSERT INTO events (ts,name,path,kind,ref,src,country) VALUES (?,?,?,?,?,?,?)')
        .bind(now, 'submit', '/', kind, '', clip(b.src, 60), req.cf?.country || '').run();
      const lines = Object.entries(rec).map(([k, v]) => `${k}: ${v}`).join('\n');
      ctx.waitUntil(notify(env, `LA AI Consultants: new ${kind}\n${lines}`));
      return json({ ok: true });
    }
    if (url.pathname === '/api/stats') {
      if (!env.STATS_KEY || url.searchParams.get('key') !== env.STATS_KEY) return new Response('Not found', { status: 404 });
      const days = Math.min(90, Number(url.searchParams.get('days')) || 30);
      const since = new Date(Date.now() - days * 864e5).toISOString();
      const q = (sql) => env.DB.prepare(sql).bind(since).all().then(r => r.results);
      const [byDay, visits, other, refs, srcs] = await Promise.all([
        q("SELECT substr(ts,1,10) d, sum(name='view') views, sum(name='visit') taps, sum(name='message') emails FROM events WHERE ts>=? AND src!='qa' GROUP BY d ORDER BY d DESC"),
        q("SELECT kind, count(*) n FROM events WHERE ts>=? AND name='visit' AND src!='qa' GROUP BY kind ORDER BY n DESC"),
        q("SELECT path, count(*) n FROM events WHERE ts>=? AND name='view' AND src!='qa' GROUP BY path ORDER BY n DESC"),
        q("SELECT ref, count(*) n FROM events WHERE ts>=? AND name='view' AND ref!='' AND src!='qa' GROUP BY ref ORDER BY n DESC LIMIT 15"),
        q("SELECT src, count(*) n FROM events WHERE ts>=? AND name='view' AND src!='' AND src!='qa' GROUP BY src ORDER BY n DESC LIMIT 15"),
      ]);
      const esc = (v) => String(v ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
      const table = (title, rows, cols) => `<h2>${title}</h2>` + (rows.length ? `<table>${rows.map(r => `<tr>${cols.map(c => `<td>${esc(r[c])}</td>`).join('')}</tr>`).join('')}</table>` : '<p>None yet.</p>');
      const page = `<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Stats</title>
<style>body{font:16px/1.4 system-ui;margin:16px;background:#F1F5F7;color:#0F1B26}h1{font-size:22px}h2{font-size:16px;margin:20px 0 6px}table{border-collapse:collapse;width:100%;max-width:560px}td{padding:6px 4px;border-bottom:1px solid #D5E0E6}td:last-child{text-align:right}</style>
<h1>Directory stats, last ${days} days</h1>
<p>Opening this page marks this browser as yours, so your own visits stop counting. Robots and our test browsers never count. Before Oct 17 noon, numbers include our own testing.</p>
${table('Each day: views, taps to a consultant, email clicks', byDay, ['d', 'views', 'taps', 'emails'])}
${table('Taps per consultant', visits, ['kind', 'n'])}
${table('Views per page', other, ['path', 'n'])}
${table('Came from (website)', refs, ['ref', 'n'])}
${table('Came from (link tag)', srcs, ['src', 'n'])}`;
      return new Response(page, { headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'set-cookie': 'nocount=1; Path=/; Max-Age=315360000; Secure; SameSite=Lax' } });
    }
    if (url.pathname === '/api/blog-runway') {
      if (!env.STATS_KEY || url.searchParams.get('key') !== env.STATS_KEY) return new Response('Not found', { status: 404 });
      return json(await blogRunway(env));
    }
    if (url.pathname.startsWith('/api/')) return json({ ok: false }, 404);
    if (url.pathname === '/sitemap.xml') return sitemapWithBlog(req, env);
    if (url.pathname === '/llms.txt') return llmsWithBlog(req, env);
    if (url.pathname === '/blog/' || url.pathname === '/blog') return blogList(req, env);
    const slugMatch = url.pathname.match(/^\/blog\/([a-z0-9-]+)\/?$/);
    if (slugMatch) return blogPostPage(env, slugMatch[1]);
    return env.ASSETS.fetch(req);
  },

  // Cron trigger (wrangler.toml [triggers]): daily, publishes due posts and warns on low runway.
  async scheduled(event, env, ctx) {
    ctx.waitUntil(runDailyCron(env));
  },
};
