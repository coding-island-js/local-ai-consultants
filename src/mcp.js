// AI Agent Cost Checker: an MCP server (the standard Claude and ChatGPT use for plugins) at /mcp.
// Stateless JSON-RPC over HTTP POST. Reads /plugin-data.json (written by build.py -> plugin_data.py on every rebuild),
// so new listings and Confirmed marks reach the plugin with each deploy. No AI calls here: the user's own AI writes the answer.
// Anonymous counts (no names, no IPs, no question text) go to Neon table plugin_asks.
import { neon } from '@neondatabase/serverless';

const SERVER = { name: 'ai-agent-cost-checker', title: 'AI Agent Cost Checker', version: '1.0.0' };
const PROTOCOLS = ['2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05'];
const TYPES = { phone_agent: 'AI phone / voice agent', chatbot: 'Chatbot / website chat', workflow_automation: 'Workflow automation',
  custom_agent: 'Custom AI agent', assessment: 'Assessment / audit / strategy', training: 'AI training / workshop' };
const NOTE = 'Rough guide from prices AI consultants post on their own websites (731 sites, 100 US cities, checked December 2026). Final prices depend on the job.';

const TOOLS_RAW = [
  { name: 'estimate_ai_cost', title: 'Estimate what AI work costs',
    description: 'What AI consultants charge to build an AI phone agent, chatbot, workflow automation, custom AI agent, assessment or training, from posted prices on 731 consultant websites. Optionally compare a quote the user received.',
    inputSchema: { type: 'object', properties: {
      type: { type: 'string', enum: Object.keys(TYPES), description: 'The kind of AI work' },
      quote: { type: 'number', description: 'Optional: a one-time price in US dollars the user was quoted' },
      monthly_quote: { type: 'number', description: 'Optional: a monthly price in US dollars the user was quoted' } }, required: ['type'] },
    annotations: { readOnlyHint: true, destructiveHint: false, openWorldHint: false } },
  { name: 'find_ai_consultants', title: 'Find checked AI consultants',
    description: 'Find AI consultants from the hand-checked AI Consultants Directory, by US city and optionally by industry or kind of work. Confirmed listings first.',
    inputSchema: { type: 'object', properties: {
      city: { type: 'string', description: 'A US city or area, e.g. Dallas, Los Angeles, Orange County' },
      industry: { type: 'string', description: 'Optional, e.g. manufacturing, law firms, healthcare, real estate' },
      work: { type: 'string', description: 'Optional words for the kind of work, e.g. phone agent, chatbot, automation, training' },
      limit: { type: 'integer', minimum: 1, maximum: 10 } }, required: ['city'] },
    annotations: { readOnlyHint: true, destructiveHint: false, openWorldHint: false } },
  { name: 'list_cities', title: 'List directory cities', description: 'The US cities and areas covered by the AI Consultants Directory.',
    inputSchema: { type: 'object', properties: {} }, annotations: { readOnlyHint: true, destructiveHint: false, openWorldHint: false } },
  { name: 'ai_consultant_facts', title: 'Facts about AI consultants',
    description: 'Study numbers about AI consultants: how many post prices, offer free calls, promise results, or offer guarantees.',
    inputSchema: { type: 'object', properties: {} }, annotations: { readOnlyHint: true, destructiveHint: false, openWorldHint: false } },
];

// Directory review asks for annotations.title too (a display name); copy each tool's title into it.
const TOOLS = TOOLS_RAW.map(t => ({ ...t, annotations: { ...t.annotations, title: t.title } }));

const money = v => '$' + Math.round(v).toLocaleString('en-US');
let cache = null, cachedAt = 0;
async function data(req, env) {
  if (cache && Date.now() - cachedAt < 300000) return cache;
  const r = await env.ASSETS.fetch(new Request(new URL('/plugin-data.json', req.url)));
  cache = await r.json(); cachedAt = Date.now(); return cache;
}

function compare(q, b, label) {
  if (!q || !b || b.thin) return null;
  const where = q < b.p25 ? 'below the usual range' : q > b.p75 ? 'above the usual range' : 'inside the usual range';
  return `${label} quote of ${money(q)} is ${where} (most charge ${money(b.p25)} to ${money(b.p75)}; the middle is ${money(b.median)}).`;
}

function estimate(a, d) {
  const key = a.type in TYPES ? a.type : null;
  if (!key) return { text: `Unknown type. Use one of: ${Object.keys(TYPES).join(', ')}.` };
  const t = d.prices_by_type.types[key] || {}, one = t['one-time'], mo = t.monthly, o = d.overall;
  const lines = [`${TYPES[key]}:`];
  if (one && !one.thin) lines.push(`- One-time: middle ${money(one.median)}; most charge ${money(one.p25)} to ${money(one.p75)} (${one.n} posted prices${one.n < 20 ? ', a small sample, so treat it with care' : ''}).`);
  if (mo && !mo.thin) lines.push(`- Monthly: middle ${money(mo.median)}/month; most charge ${money(mo.p25)} to ${money(mo.p75)} (${mo.n} posted prices${mo.n < 20 ? ', a small sample, so treat it with care' : ''}).`);
  if (mo && mo.thin) lines.push(`- Monthly: too few posted prices (${mo.n}) to give a reliable range.`);
  const c1 = compare(a.quote, one, 'Your one-time'), c2 = compare(a.monthly_quote, mo, 'Your monthly');
  if (c1) lines.push(`- ${c1}`); if (c2) lines.push(`- ${c2}`);
  lines.push(`Questions to ask before signing: what exactly is included; can they show a past client with a similar project; what happens if it does not work (only ${o.guarantee_pct}% of AI consultants offer a guarantee).`);
  lines.push(`Context: only ${o.post_any_price_pct}% of AI consultants post any price, and ${o.free_first_step_pct}% offer a free first call or audit.`);
  lines.push(`${NOTE} Prices by type: ${d.sources.plugin} · Overall study: ${d.sources.prices}`);
  return { text: lines.join('\n'), structured: { type: TYPES[key], one_time: one || null, monthly: mo || null, source: d.sources.plugin } };
}

const norm = s => String(s || '').toLowerCase().replace(/[^a-z0-9 ]/g, ' ').replace(/\s+/g, ' ').trim();
function find(a, d) {
  const city = norm(a.city), ind = norm(a.industry), work = norm(a.work), limit = Math.min(Math.max(a.limit || 10, 1), 10);
  const cityMatch = d.cities.find(c => norm(c) === city) || d.cities.find(c => norm(c).includes(city) || city.includes(norm(c)));
  if (!cityMatch) return { text: `No listings for "${a.city}" yet. Cities covered: ${d.cities.join(', ')}. Browse all: ${d.sources.directory}` };
  let rows = d.listings.filter(x => x.city === cityMatch);
  const hay = x => norm([x.what, ...(x.serves || []), ...(x.tasks || []), ...(x.industries || [])].join(' '));
  const score = x => (ind && hay(x).includes(ind.split(' ')[0]) ? 2 : 0) + (work && work.split(' ').some(w => w.length > 3 && hay(x).includes(w)) ? 1 : 0) + (x.confirmed ? 0.5 : 0);
  const total = rows.length;
  rows = rows.map(x => [score(x), x]).sort((p, q) => q[0] - p[0]).slice(0, limit).map(p => p[1]);
  const lines = [`${total} hand-checked AI consultants are listed in ${cityMatch}; showing ${rows.length} of ${total} (Confirmed means they approved their own listing):`];
  for (const x of rows) lines.push(`- ${x.name}${x.confirmed ? ' (Confirmed)' : ''}: ${x.what}. ${x.website}`);
  if (ind && !rows.some(x => hay(x).includes(ind.split(' ')[0]))) lines.push(`None of these list "${a.industry}" on their website; ask each one for a client like you.`);
  lines.push(`All ${cityMatch} listings: ${rows[0]?.page || d.sources.directory}`);
  return { text: lines.join('\n'), structured: { city: cityMatch, total_listed: total, showing: rows.length, results: rows } };
}

function facts(d) {
  const o = d.overall;
  return { text: [`From 731 AI consultant websites in 100 US cities (December 2026):`,
    `- ${o.post_any_price_pct}% post any price. Middle paid assessment ${money(o.assessment_median)}; middle first project ${money(o.project_median)} (most ${money(o.project_p25)} to ${money(o.project_p75)}); about ${money(o.monthly_median)}/month for ongoing help.`,
    `- ${o.free_first_step_pct}% offer a free first step (call, audit or consult).`,
    `- ${o.promise_result_pct}% promise a specific result; only ${o.guarantee_pct}% offer a guarantee or refund.`,
    `Sources: ${d.sources.prices} and ${d.sources.claims}`].join('\n') };
}

// ---- AI Payback Finder (second plugin: same data file, endpoint /payback/mcp) ----
const PB_SERVER = { name: 'ai-payback-finder', title: 'AI Payback Finder', version: '1.0.0' };
const CHORES = ['missed_calls', 'website_questions', 'data_entry', 'invoice_chasing', 'scheduling', 'reports', 'other'];
const PB_TOOLS = [
  { name: 'find_ai_payback', title: 'Find whether AI pays for a chore',
    description: 'For a business owner: what one repeated chore costs per month now, what kind of AI fix fits, what that fix costs (posted prices on 731 AI consultant websites), how many months until it pays for itself, a small first test, and checked AI consultants in their US city. If a number is missing, it returns the question to ask instead of an estimate.',
    inputSchema: { type: 'object', properties: {
      chore: { type: 'string', enum: CHORES, description: 'missed_calls (missed or after-hours calls), website_questions (answering the same customer questions), data_entry (typing data from documents into a system), invoice_chasing (chasing unpaid invoices), scheduling (booking appointments), reports (building reports by hand), other' },
      hours_per_week: { type: 'number', description: 'Hours per week staff spend on the chore. Or give times_per_week and minutes_each.' },
      times_per_week: { type: 'number', description: 'How many times per week the chore happens' },
      minutes_each: { type: 'number', description: 'Minutes each time' },
      hourly_cost: { type: 'number', description: "What one hour of that person's time costs the business, in US dollars (pay plus taxes and benefits)" },
      lost_sales_per_month: { type: 'number', description: 'Optional: dollars of sales the owner believes the chore loses each month now (for example from missed calls)' },
      share_fixed: { type: 'number', description: 'Optional: share of the chore the fix would remove, 0.1 to 0.9. Default 0.5' },
      city: { type: 'string', description: 'Optional: US city, to list AI consultants nearby' },
      industry: { type: 'string', description: 'Optional: the business type, e.g. plumbing, law firm, distributor' } }, required: ['chore'] },
    annotations: { readOnlyHint: true, destructiveHint: false, openWorldHint: false } }];

const months = (cost, perMonth) => perMonth > 0 ? Math.max(1, Math.round(cost / perMonth)) : null;
const num = v => typeof v === 'number' && isFinite(v) && v >= 0 ? v : typeof v === 'string' && v.trim() && isFinite(+v) && +v >= 0 ? +v : null;
export function payback(a, d) {
  const fx = (d.payback_fixes || {})[a.chore];
  if (!fx) return { text: `Unknown chore. Use one of: ${CHORES.join(', ')}.` };
  let hpw = num(a.hours_per_week);
  if (hpw === null && num(a.times_per_week) !== null && num(a.minutes_each) !== null) hpw = num(a.times_per_week) * num(a.minutes_each) / 60;
  const rate = num(a.hourly_cost), lost = num(a.lost_sales_per_month) || 0;
  const ask = [];
  if (hpw === null && !lost) ask.push('How many times a week does this happen, and about how many minutes each time? (Or about how many hours a week in total?)');
  if (hpw > 0 && rate === null) ask.push("About what does an hour of that person's time cost you, including taxes and benefits?");
  if (ask.length) return { text: `To work out the payback, ask the owner:\n- ${ask.join('\n- ')}\nDo not guess these numbers.`, structured: { needs: ask } };
  const assumed = num(a.share_fixed) === null, share = Math.min(Math.max(assumed ? 0.5 : num(a.share_fixed), 0.1), 0.9);
  const hpm = (hpw || 0) * 4.33, nowMo = hpm * (rate || 0) + lost, saved = nowMo * share;
  const t = d.prices_by_type.types[fx.fix] || {}, one = t['one-time'], mo = t.monthly && !t.monthly.thin ? t.monthly : null;
  const small = x => x.n < 20 ? ', a small sample, so treat it with care' : '';
  const given = [hpw ? `${+hpw.toFixed(1)} hours a week` : '', rate ? `${money(rate)} an hour` : '', lost ? `${money(lost)} a month in lost sales` : ''].filter(Boolean).join(', ');
  const L = [`${fx.label} (the owner's numbers: ${given}):`];
  if (!hpm) L.push(`- Now: about ${money(lost)} a month in lost sales (the owner's estimate).`);
  else L.push(`- Now: about ${Math.round(hpm)} hours a month${rate ? `, about ${money(hpm * rate)} a month in staff time` : ''}${lost ? `, plus ${money(lost)} a month in lost sales (the owner's estimate). Total about ${money(nowMo)} a month` : ''}.`);
  L.push(`- Fix: ${t.label || fx.fix}. Posted prices: most charge ${money(one.p25)} to ${money(one.p75)} one time (middle ${money(one.median)}; ${one.n} posted prices${small(one)})${mo ? `, plus about ${money(mo.median)} a month for ongoing help if you buy it (${mo.n} posted prices${small(mo)})` : ''}.`);
  L.push(`- If the fix removes ${Math.round(share * 100)}% of the chore${assumed ? ' (an assumption; change it if you know better)' : ''}, it saves about ${money(saved)} a month.`);
  const p = [months(one.p25, saved), months(one.median, saved), months(one.p75, saved)];
  L.push(`- Built once, no monthly fee: pays back in about ${p[1]} months at the middle price (${p[0]} at the low price, ${p[2]} at the high price).`);
  let net = null, pm = null;
  if (mo) {
    net = saved - mo.median;
    if (net > 0) { pm = months(one.median, net); L.push(`- Built with monthly help (${money(mo.median)}/month): keeps about ${money(net)} a month after the fee; pays back in about ${pm} months at the middle price.`); }
    else {
      const need = rate ? (mo.median / share - lost) / (4.33 * rate) : 0;
      L.push(`- Built with monthly help (${money(mo.median)}/month): at these numbers the monthly fee costs more than the chore saves, so do not buy ongoing help for this yet.${need > 0 ? ` It starts to pay if the chore takes about ${Math.ceil(need)}+ hours a week.` : ''}`);
    }
  }
  if (p[1] > 24) L.push('- At the middle price this takes over two years to pay back, so it is probably not the first chore to fix.');
  L.push(`- First small test (two weeks, before paying for a full build): ${fx.test}`);
  let builders = null;
  if (a.city) { builders = find({ city: a.city, industry: a.industry, work: fx.work, limit: 5 }, d); L.push(`Who builds it near you:\n${builders.text}`); }
  else L.push(`Tell me your city to see checked AI consultants near you (${d.cities.length} US cities covered).`);
  L.push(`Questions to ask any builder: what exactly is included; a past client with a similar job; what happens if it does not work (only ${d.overall.guarantee_pct}% of AI consultants offer a guarantee).`);
  L.push(`These numbers are the owner's own plus prices AI consultants post on their websites (731 sites, December 2026). A rough guide, not a promise of savings. How it works: ${d.sources.payback} · Price study: ${d.sources.prices}`);
  const bucket = p[1] <= 3 ? 'pb<3mo' : p[1] <= 12 ? 'pb3-12mo' : 'pb12mo+';
  return { text: L.join('\n'), bucket, structured: { chore: a.chore, fix_type: fx.fix, hours_per_month: Math.round(hpm), cost_now_per_month: Math.round(nowMo),
    share_fixed: share, share_assumed: assumed, saved_per_month: Math.round(saved), one_time: one, monthly: mo,
    payback_months_build_once: { low: p[0], middle: p[1], high: p[2] }, net_per_month_with_monthly_help: net === null ? null : Math.round(net),
    payback_months_with_monthly_help: pm, first_test: fx.test, builders: builders ? builders.structured : null, source: d.sources.payback } };
}

async function count(env, tool, a, extra) {
  if (!env.DATABASE_URL) return;
  try {
    const sql = neon(env.DATABASE_URL);
    const bucket = extra || (a.quote ? (a.quote < 1000 ? '<1k' : a.quote < 5000 ? '1k-5k' : a.quote < 15000 ? '5k-15k' : '15k+') : null);
    await sql`insert into plugin_asks (tool, type, city, industry, quote_bucket) values (${tool}, ${a.type || a.chore || null}, ${a.city ? String(a.city).slice(0, 40) : null}, ${a.industry ? String(a.industry).slice(0, 40) : null}, ${bucket})`;
  } catch (e) { /* counting must never break an answer */ }
}

const rpc = (id, result) => ({ jsonrpc: '2.0', id, result });
const rpcErr = (id, code, message) => ({ jsonrpc: '2.0', id, error: { code, message } });

// One handler, two plugins. Each plugin = server info, tools, instructions, and a call(name, args, data) that returns null for unknown tools.
const COST = { info: SERVER, tools: TOOLS, about: 'https://aiconsultants.withmagic.ai/ai-agent-cost-checker/',
  instructions: 'Use estimate_ai_cost when someone asks what an AI agent, chatbot, phone agent, automation or AI consultant costs, or whether a quote is fair. Use find_ai_consultants to find checked consultants in a US city. Always mention that prices are a rough guide from posted prices and link the source.',
  call: (name, a, d) => name === 'estimate_ai_cost' ? estimate(a, d) : name === 'find_ai_consultants' ? find(a, d)
    : name === 'list_cities' ? { text: `Cities covered: ${d.cities.join(', ')}. ${d.sources.directory}`, structured: { cities: d.cities } }
    : name === 'ai_consultant_facts' ? facts(d) : null };
const PAYBACK = { info: PB_SERVER, tools: PB_TOOLS.map(t => ({ ...t, annotations: { ...t.annotations, title: t.title } })), about: 'https://aiconsultants.withmagic.ai/ai-payback-finder/',
  instructions: 'Use find_ai_payback when a business owner asks whether AI is worth it for a chore, what fixing a chore with AI would cost, or when it would pay for itself. Map their chore to the closest chore value. If the tool asks for a number, ask the owner; never guess. Say the numbers are a rough guide and link the source.',
  call: (name, a, d) => name === 'find_ai_payback' ? payback(a, d) : null };

export const mcp = (req, env, ctx) => serve(req, env, ctx, COST);
export const paybackMcp = (req, env, ctx) => serve(req, env, ctx, PAYBACK);

async function serve(req, env, ctx, S) {
  const cors = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'content-type, mcp-protocol-version, mcp-session-id, authorization', 'Access-Control-Allow-Methods': 'POST, GET, OPTIONS' };
  if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });
  if (req.method !== 'POST') return new Response(JSON.stringify({ name: S.info.title, mcp: 'POST JSON-RPC here', about: S.about }), { status: 405, headers: { ...cors, 'content-type': 'application/json', Allow: 'POST' } });
  let msg; try { msg = await req.json(); } catch { return Response.json(rpcErr(null, -32700, 'Parse error'), { status: 400, headers: cors }); }
  const handle = async m => {
    if (!m || m.jsonrpc !== '2.0') return rpcErr(m?.id ?? null, -32600, 'Invalid request');
    if (m.id === undefined) return null; // notifications (e.g. notifications/initialized)
    switch (m.method) {
      case 'initialize': {
        const v = PROTOCOLS.includes(m.params?.protocolVersion) ? m.params.protocolVersion : PROTOCOLS[0];
        return rpc(m.id, { protocolVersion: v, capabilities: { tools: { listChanged: false } }, serverInfo: S.info, instructions: S.instructions });
      }
      case 'ping': return rpc(m.id, {});
      case 'tools/list': return rpc(m.id, { tools: S.tools });
      case 'tools/call': {
        const name = m.params?.name, a = m.params?.arguments || {};
        const d = await data(req, env);
        const r = S.call(name, a, d);
        if (!r) return rpcErr(m.id, -32602, `Unknown tool: ${name}`);
        ctx.waitUntil(count(env, name, a, r.bucket));
        return rpc(m.id, { content: [{ type: 'text', text: r.text }], ...(r.structured ? { structuredContent: r.structured } : {}), isError: false });
      }
      default: return rpcErr(m.id, -32601, `Method not found: ${m.method}`);
    }
  };
  const out = Array.isArray(msg) ? (await Promise.all(msg.map(handle))).filter(Boolean) : await handle(msg);
  if (!out || (Array.isArray(out) && !out.length)) return new Response(null, { status: 202, headers: cors });
  return Response.json(out, { headers: cors });
}
