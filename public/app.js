(() => {
  const q = new URLSearchParams(location.search);
  const ev = (name, kind) => {
    const body = JSON.stringify({ name, kind: kind || '', path: location.pathname, ref: document.referrer || '', src: q.get('utm_source') || q.get('src') || '' });
    try { navigator.sendBeacon('/api/event', new Blob([body], { type: 'application/json' })); } catch (e) {}
  };
  ev('view');
  document.querySelectorAll('a.visit[data-name]').forEach(a => a.addEventListener('click', () => ev('visit', a.dataset.name)));
  document.querySelectorAll('details').forEach(d => d.addEventListener('toggle', () => { if (d.open) ev('open', d.querySelector('.b').textContent.trim()); }));
  document.querySelectorAll('a.src[data-cs]').forEach(a => a.addEventListener('click', () => ev('casestudy', a.dataset.cs)));
  document.querySelectorAll('a[href^="mailto:"]').forEach(a => a.addEventListener('click', () => ev('message')));
  const chips = document.querySelectorAll('.chip:not(.more)');
  const find = document.querySelector('input.find');
  let want = '';
  const apply = () => {
    const typed = (find ? find.value : '').toLowerCase().split(/\s+/).filter(Boolean);
    const words = typed.length < 3 ? typed : []; // sentences go to smart search, not the word filter
    document.querySelectorAll('li[data-serves]').forEach(li => {
      li.hidden = (want && !li.dataset.serves.split('|').includes(want)) || !words.every(w => (li.dataset.find || '').includes(w));
    });
    document.querySelectorAll('.sec').forEach(h => { const ul = h.nextElementSibling; if (!ul || ul.tagName !== 'UL') return; h.hidden = ![...ul.children].some(li => !li.hidden); ul.hidden = h.hidden; });
  };
  chips.forEach(c => c.addEventListener('click', () => {
    chips.forEach(x => x.classList.toggle('on', x === c));
    want = c.dataset.serves;
    apply();
    if (want) ev('filter', want);
  }));
  if (find) {
    find.addEventListener('input', apply);
    find.addEventListener('change', () => { if (find.value.trim()) ev('search', find.value.trim().slice(0, 60)); });
  }
  const more = document.querySelector('.chip.more');
  if (more) more.addEventListener('click', () => { const box = more.parentElement; const open = box.classList.toggle('open'); more.setAttribute('aria-expanded', open); more.textContent = open ? 'Less' : 'More'; });

  // Smart search (docs/SMART_SEARCH_SPEC.md)
  const form = document.querySelector('form.ask-form');
  if (form) {
    const box = form.querySelector('#ask-q'), status = document.getElementById('ask-status');
    const out = document.getElementById('ask-results'), list = out.querySelector('.ask-list'), h = document.getElementById('ask-h');
    const skip = document.querySelector('a.skip'), city = form.dataset.city;
    const all = (() => { try { return JSON.parse(document.getElementById('all-listings').textContent); } catch (e) { return []; } })();
    const esc = (t) => String(t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const say = (t) => { status.textContent = t; };
    const reset = () => { out.hidden = true; list.innerHTML = ''; skip.hidden = true; say(''); history.replaceState(null, '', location.pathname); };
    const card = (m) => {
      const li = document.querySelector(`li[data-lid="${CSS.escape(m.lid)}"]`);
      if (li) { const c = li.cloneNode(true); c.hidden = false; c.removeAttribute('data-serves'); c.removeAttribute('data-lid'); c.querySelector('details').open = false; return c.outerHTML; }
      const x = all.find(a => a.lid === m.lid);
      if (!x) return '';
      return `<li class="hcard"><div class="row hrow"><span class="mid"><span class="b">${esc(x.b)}</span><span class="d">${esc(x.t)} &middot; ${esc(x.w)}</span>` +
        (x.v ? '<span class="pills"><span class="pill pill-ok">&#10003; Confirmed</span></span>' : '') + `</span></div>` +
        `<p class="acts"><a class="visit" href="${esc(x.u)}" target="_blank" rel="noopener" data-name="${esc(x.b)}">Visit website &#8599;</a> <a href="/${esc(x.cs)}/">See all in ${esc(x.cn)}</a></p></li>`;
    };
    const verified = (m) => { const li = document.querySelector(`li[data-lid="${CSS.escape(m.lid)}"]`); return li ? li.dataset.v === '1' : !!(all.find(a => a.lid === m.lid) || {}).v; };
    const keyword = (note) => { if (find) { apply(); } if (note) say(note); };
    async function ask(q) {
      const words = q.trim().split(/\s+/).filter(Boolean);
      history.replaceState(null, '', location.pathname + '?ask=' + encodeURIComponent(q));
      if (q.trim().length < 3) { out.hidden = true; return keyword(''); }
      say('Finding matches...'); ev('ask', q.slice(0, 60));
      let d = {};
      try { const r = await fetch('/api/search', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ q, city }) }); d = await r.json(); } catch (e) { d = { fallback: true }; }
      if (d.fallback) { out.hidden = true; return keyword(city ? 'Showing keyword results.' : 'Search is busy right now. Pick your city below.'); }
      let ms = d.matches || [];
      ms.sort((a, b) => (verified(b) - verified(a)) || (b.score - a.score)); // Confirmed first (same rule as the lists), then best match
      if (!ms.length) { out.hidden = true; ev('ask_none', q.slice(0, 60)); if (find) { find.value = ''; apply(); find.value = q; } return say(city ? `No strong match for “${q}”. Here is everyone in this city, or try describing the task another way.` : `No strong match for “${q}”. Try describing the task another way, or pick your city below.`); }
      if (find) { document.querySelectorAll('li[data-serves]').forEach(li => { li.hidden = false; }); document.querySelectorAll('.sec').forEach(x => { x.hidden = false; }); }
      list.innerHTML = ms.map(card).join('');
      const cn = !city && d.city ? ((all.find(a => a.cs === d.city) || {}).cn || '') : '';
      h.textContent = `Best matches${cn ? ' in ' + cn : ''} for “${q.length > 60 ? q.slice(0, 57) + '...' : q}”`;
      out.hidden = false; skip.hidden = false; out.classList.remove('flash'); void out.offsetWidth; out.classList.add('flash');
      say(`${ms.length} best ${ms.length === 1 ? 'match' : 'matches'} found.`);
      list.querySelectorAll('a.visit[data-name]').forEach(a => a.addEventListener('click', () => ev('visit', a.dataset.name)));
    }
    form.addEventListener('submit', (e) => { e.preventDefault(); const q = box.value.trim(); if (q) ask(q); else reset(); });
    box.addEventListener('keydown', (e) => { if (e.key === 'Escape') { box.value = ''; reset(); if (find) apply(); } });
    box.addEventListener('search', () => { if (!box.value) { reset(); if (find) apply(); } });
    form.querySelectorAll('button.eg').forEach(b => b.addEventListener('click', () => { box.value = b.textContent; ask(b.textContent); }));
    out.querySelector('.ask-clear').addEventListener('click', () => { box.value = ''; reset(); if (find) apply(); box.focus(); });
    skip.addEventListener('click', (e) => { e.preventDefault(); out.focus(); });
    const pre = q.get('ask');
    if (pre) { box.value = pre; ask(pre); }
  }
})();
