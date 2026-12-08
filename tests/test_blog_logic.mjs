// tests/test_blog_logic.mjs — unit tests for src/blog.js's pure functions.
// Run with: node tests/test_blog_logic.mjs
// No network, no wrangler, no Neon database. These are the parts of the blog drip
// that do NOT need a live database to verify: sitemap/llms.txt merging, runway math,
// and that the HTML renderers produce the expected tags without crashing.

import assert from 'node:assert/strict';
import { mergeSitemap, mergeLlms, computeRunway, renderBlogList, renderBlogPost, SITE } from '../src/blog.js';

let pass = 0, fail = 0;
function test(name, fn) {
  try { fn(); pass++; console.log(`PASS  ${name}`); }
  catch (err) { fail++; console.log(`FAIL  ${name}\n      ${err.message}`); }
}

const basePosts = [
  { slug: 'ai-consultant-hourly-rate', title: 'AI Consultant Hourly Rate', meta_description: 'Real numbers.', publish_at: '2026-12-15T16:00:00Z', updated_at: '2026-12-15T16:00:00Z' },
];

test('mergeSitemap inserts a <url> before </urlset>', () => {
  const base = '<?xml version="1.0"?><urlset><url><loc>https://x/</loc></url></urlset>';
  const out = mergeSitemap(base, basePosts);
  assert.match(out, /<loc>https:\/\/aiconsultants\.withmagic\.ai\/blog\/ai-consultant-hourly-rate\/<\/loc>/);
  assert.match(out, /<\/urlset>$/);
});

test('mergeSitemap is a no-op with zero posts', () => {
  const base = '<urlset><url><loc>https://x/</loc></url></urlset>';
  assert.equal(mergeSitemap(base, []), base);
});

test('mergeSitemap never crashes on a malformed base', () => {
  assert.equal(mergeSitemap('not xml at all', basePosts), 'not xml at all');
});

test('mergeLlms appends a ## Blog section', () => {
  const out = mergeLlms('# Local AI Consultants\n\nSome intro.\n', basePosts);
  assert.match(out, /## Blog/);
  assert.match(out, /AI Consultant Hourly Rate: https:\/\/aiconsultants\.withmagic\.ai\/blog\/ai-consultant-hourly-rate\//);
});

test('mergeLlms is a no-op with zero posts', () => {
  const txt = '# Local AI Consultants\n';
  assert.equal(mergeLlms(txt, []), txt);
});

test('computeRunway: zero scheduled posts is "empty" and always warns', () => {
  const r = computeRunway(0, null);
  assert.equal(r.level, 'empty');
  assert.ok(r.message);
});

test('computeRunway: far-future last post is "ok" and silent', () => {
  const now = new Date('2026-12-08T16:00:00Z');
  const r = computeRunway(20, '2027-06-01T16:00:00Z', now);
  assert.equal(r.level, 'ok');
  assert.equal(r.message, null);
  assert.equal(r.daysRemaining, 175);
});

test('computeRunway: 45 days out is "warning"', () => {
  const now = new Date('2026-12-08T16:00:00Z');
  const r = computeRunway(5, '2027-01-22T16:00:00Z', now);
  assert.equal(r.level, 'warning');
  assert.match(r.message, /WARNING/);
});

test('computeRunway: 10 days out is "urgent"', () => {
  const now = new Date('2026-12-08T16:00:00Z');
  const r = computeRunway(2, '2026-12-18T16:00:00Z', now);
  assert.equal(r.level, 'urgent');
  assert.match(r.message, /URGENT/);
});

test('renderBlogList renders a link per post and the canonical URL', () => {
  const html = renderBlogList(basePosts);
  assert.match(html, /<link rel="canonical" href="https:\/\/aiconsultants\.withmagic\.ai\/blog\/">/);
  assert.match(html, /href="\/blog\/ai-consultant-hourly-rate\/"/);
});

test('renderBlogList handles zero posts without crashing', () => {
  const html = renderBlogList([]);
  assert.match(html, /Nothing published yet/);
});

test('renderBlogPost includes Article + FAQPage JSON-LD and escapes title', () => {
  const post = {
    slug: 'is-an-ai-consultant-worth-it',
    title: 'Is <b>AI</b> Worth It?',
    meta_description: 'Usually yes.',
    body_html: '<p class="answer">Usually yes.</p>',
    publish_at: '2026-12-09T16:00:00Z',
    faq_json: [['Is it worth it?', 'Usually, yes.']],
  };
  const html = renderBlogPost(post);
  assert.match(html, /"@type":"Article"/);
  assert.match(html, /"@type":"FAQPage"/);
  assert.match(html, /Is &lt;b&gt;AI&lt;\/b&gt; Worth It\?/);
  assert.match(html, /<link rel="canonical" href="https:\/\/aiconsultants\.withmagic\.ai\/blog\/is-an-ai-consultant-worth-it\/">/);
});

console.log(`\n${pass} passed, ${fail} failed`);
if (fail) process.exit(1);
