// src/blog.js — pure rendering + data-merge helpers for the Neon-backed blog drip.
//
// Nothing in this file touches a Workers-only API (no `env`, no `fetch` to a binding,
// no D1, no Neon client). That is deliberate: it means every function here can be
// unit-tested with plain `node tests/test_blog_logic.mjs`, no `wrangler dev` and no
// live database required. src/index.js is the only file that wires these functions to
// the Neon database and to the Worker's env bindings.

export const SITE = 'https://aiconsultants.withmagic.ai';

export const e = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function foot() {
  return `<p class="guide-link"><a href="/guides/ai-consultant-prices/">What do AI consultants charge? See real prices &#8594;</a></p>
<p class="guide-link"><a href="/guides/questions-to-ask/">Questions to ask before you hire one &#8594;</a></p>
<footer>
<p><b>Is this you? Or do you want to be on the list?</b> Email me at <a href="mailto:raj@withmagic.ai?subject=AI%20consultants%20list">raj@withmagic.ai</a>. Listing is free.</p>
<p>I'm Raj, and I live in LA. I put this list together, and I also do <a href="https://ai.withmagic.ai/?utm_source=aiconsultants.withmagic.ai&amp;utm_medium=footer" target="_blank" rel="noopener">AI work for local businesses&nbsp;&#8599;</a>. Nobody pays to be on it. I check every listing against the person's own website.</p>
<p><a href="/about/">About</a> &middot; <a href="/how-its-built/">How this is built</a> &middot; <a href="/changes/">Changes to the list</a> &middot; <a href="/privacy.html">Privacy</a> &middot; <a href="/blog/">Blog</a></p>
</footer>`;
}

function head(title, desc, path, ld, og = '/og.png') {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${e(title)}</title>
<meta name="description" content="${e(desc)}">
<link rel="canonical" href="${SITE}${path}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#FBF8F5">
<meta property="og:type" content="article">
<meta property="og:title" content="${e(title)}">
<meta property="og:description" content="${e(desc)}">
<meta property="og:url" content="${SITE}${path}">
<meta property="og:image" content="${SITE}${og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="/fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/fraunces-latin-900-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/style.css">
<script type="application/ld+json">${JSON.stringify(ld)}</script>
</head>
<body>
<main class="w">
`;
}

export function toISODate(v) {
  if (!v) return '';
  const d = v instanceof Date ? v : new Date(v);
  return isNaN(d) ? '' : d.toISOString().slice(0, 10);
}

export function renderBlogList(posts) {
  const title = 'Blog — Local AI Consultants';
  const desc = 'Guides on hiring and working with a local AI consultant: prices, vetting questions, and what actually works.';
  const ld = { '@context': 'https://schema.org', '@type': 'Blog', url: `${SITE}/blog/`, name: title };
  const rows = posts.length
    ? posts.map((p) => `<li class="row"><a class="p" href="/blog/${e(p.slug)}/"><span class="b">${e(p.title)}</span><span class="d">${e(p.meta_description)}</span></a></li>`).join('\n')
    : '<p>Nothing published yet. Check back soon.</p>';
  return head(title, desc, '/blog/', ld) + `<header><p class="crumb"><a href="/">All cities</a></p><h1>Blog</h1></header>
<ul class="list">${rows}</ul>
${foot()}
</main>
</body>
</html>`;
}

export function renderBlogPost(post) {
  const path = `/blog/${post.slug}/`;
  const faqs = Array.isArray(post.faq_json) ? post.faq_json : [];
  const graph = [
    {
      '@type': 'Article',
      headline: post.title,
      description: post.meta_description,
      datePublished: toISODate(post.publish_at),
      dateModified: toISODate(post.updated_at || post.publish_at),
      author: { '@type': 'Person', name: 'Raj Lakhani' },
      mainEntityOfPage: `${SITE}${path}`,
    },
  ];
  if (faqs.length) {
    graph.push({
      '@type': 'FAQPage',
      mainEntity: faqs.map(([q, a]) => ({ '@type': 'Question', name: q, acceptedAnswer: { '@type': 'Answer', text: a } })),
    });
  }
  const ld = { '@context': 'https://schema.org', '@graph': graph };
  const faqHtml = faqs.length
    ? `<div class="faq"><h2 class="sec">Questions</h2>${faqs.map(([q, a]) => `<h3>${e(q)}</h3><p>${e(a)}</p>`).join('\n')}</div>`
    : '';
  return head(post.title, post.meta_description, path, ld) +
`<header><p class="crumb"><a href="/blog/">Blog</a></p><h1>${e(post.title)}</h1><p class="meta">Published <time datetime="${toISODate(post.publish_at)}">${toISODate(post.publish_at)}</time></p></header>
<article class="guide">
${post.body_html}
${faqHtml}
</article>
${foot()}
</main>
</body>
</html>`;
}

/** Insert <url> entries for published posts before </urlset>. Never throws on a malformed base. */
export function mergeSitemap(xml, posts) {
  if (!posts || !posts.length || typeof xml !== 'string' || !xml.includes('</urlset>')) return xml;
  const urls = posts.map((p) => `<url><loc>${SITE}/blog/${e(p.slug)}/</loc><lastmod>${toISODate(p.updated_at || p.publish_at)}</lastmod></url>`).join('');
  return xml.replace('</urlset>', urls + '</urlset>');
}

/** Append a "## Blog" section listing published posts to llms.txt. */
export function mergeLlms(txt, posts) {
  if (!posts || !posts.length || typeof txt !== 'string') return txt;
  const lines = posts.map((p) => `- ${p.title}: ${SITE}/blog/${p.slug}/ — ${p.meta_description}`).join('\n');
  return txt.replace(/\n+$/, '') + `\n\n## Blog\n${lines}\n`;
}

/**
 * Runway = how many days of already-queued posts are left before the drip runs dry.
 * scheduledCount: rows with status='scheduled'. lastPublishAt: max(publish_at) among them.
 * Levels: 'empty' (nothing queued at all), 'urgent' (<30 days), 'warning' (<60 days), 'ok'.
 */
export function computeRunway(scheduledCount, lastPublishAt, now = new Date()) {
  const count = Number(scheduledCount) || 0;
  if (!count || !lastPublishAt) {
    return {
      scheduledCount: count,
      daysRemaining: 0,
      lastPublishAt: null,
      level: 'empty',
      message: 'AI Consultants blog runway: 0 posts queued. The drip stops the moment the current post goes live — write and load the next batch now.',
    };
  }
  const last = lastPublishAt instanceof Date ? lastPublishAt : new Date(lastPublishAt);
  const daysRemaining = Math.ceil((last.getTime() - now.getTime()) / 86400000);
  let level = 'ok';
  if (daysRemaining < 30) level = 'urgent';
  else if (daysRemaining < 60) level = 'warning';
  const message = level === 'ok' ? null :
    `AI Consultants blog runway: ${count} post(s) queued, last one goes live ${toISODate(last)} (${daysRemaining} day(s) from now). ` +
    (level === 'urgent' ? 'URGENT: under 30 days of runway left — write and load more posts now.' : 'WARNING: under 60 days of runway left — plan the next batch.');
  return { scheduledCount: count, daysRemaining, lastPublishAt: toISODate(last), level, message };
}
