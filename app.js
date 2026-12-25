{
const $ = s => document.querySelector(s), main = $('#main'), q = $('#q');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const href = u => /^https?:\/\//.test(u || '') ? esc(u) : '#';
const out = (u, t) => `<a href="${href(u)}" target="_blank" rel="noopener">${esc(t)}</a>`;
const day = d => d ? new Date(d + 'T00:00').toLocaleDateString('en-GB', {day:'numeric', month:'short', year:'numeric'}) : 'Date not shown';
const mins = s => s ? (s < 60 ? s + ' sec' : Math.round(s / 60) + ' min') : '';
const row = (...a) => a.filter(Boolean).join(' · ');
const files = ['portfolio','team','articles','videos','playlists','podcast','appearances','newsletters','social','news','notes','status'];
const D = {}, PAGE = 60; let shown = PAGE, filt = {};

const item = (title, meta, body = '', id = '') => `<li${id ? ` id="${esc(id)}"` : ''}><h3>${title}</h3><p class="meta">${meta}</p>${body}</li>`;
const para = t => t ? `<p>${esc(t)}</p>` : '';
const S = {
  portfolio: {name:'Portfolio', two:1, facets:[['Status', x => [x.status || 'Not stated']], ['Sector', x => x.tags], ['Stage', x => [x.stage.split(',')[0]]]],
    note:'The companies Kalaari lists on its own website. It has backed others that it no longer lists.',
    card: x => item(out(x.web || x.url, x.name), esc(row(x.stage, x.status || 'Status not stated', x.tags.join(', '))), para(x.desc || x.line) + (x.founders.length ? `<p class="meta">Founders and leaders: ${esc(x.founders.map(f => f.name).join(', '))}</p>` : '') + (x.why ? `<p><strong>Why Kalaari invested:</strong> ${esc(x.why)}</p>` : '') + (x.note ? `<p class="note">${esc(x.note)} ${out(x.noteUrl, 'Source')}</p>` : '') + `<p class="meta">${out(x.url, 'Kalaari page')}</p>`, x.id)},
  team: {name:'Team', two:1, facets:[], note:'As listed on Kalaari’s team page.',
    card: x => item(out(x.url, x.name), esc(x.role), para(x.desc) + (x.deals.length ? `<p class="meta">Companies shown on their profile: ${x.deals.map(d => `<a href="#portfolio" data-find="${esc(coName(d))}">${esc(coName(d))}</a>`).join(', ')}</p>` : '') + (x.linkedin ? `<p class="meta">${out(x.linkedin, 'LinkedIn')}</p>` : ''))},
  articles: {name:'Articles', facets:[['Type', x => [x.kind]]], note:'Dates are the ones shown on Kalaari’s site. Many older pieces carry a 2026 date from its redesign.',
    card: x => item(out(x.url, x.title), esc(row(day(x.date), x.kind, x.section)), para(x.desc))},
  videos: {name:'Videos', note:'Kalaari’s own channel, plus interviews and talks on other channels.', facets:[['Channel', x => [x.channel || 'Kalaari Capital']], ['Format', x => [{short:'Short', live:'Live or premiere'}[x.kind] || 'Video']], ['Year', x => [x.date.slice(0,4) || 'Undated']]], sorts:1,
    card: x => item(out('https://www.youtube.com/watch?v=' + x.id, x.title), esc(row(x.channel, day(x.date), mins(x.sec), x.views != null && x.views.toLocaleString('en-IN') + ' views')), para(x.desc))},
  podcast: {name:'Podcast', facets:[], after: () => `<h2>Guest appearances on other shows</h2><ul class="list">${D.appearances.map(x => item(out(x.url, x.title), esc(row(x.show, day(x.date), mins(x.sec))))).join('')}</ul>`,
    card: x => item(out(x.url, x.title), esc(row(day(x.date), mins(x.sec))), para(x.desc))},
  newsletters: {name:'Newsletters', facets:[['Publication', x => [x.source]]], card: x => item(out(x.url, x.title), esc(row(day(x.date), x.source)), para(x.desc))},
  social: {name:'Social', facets:[['Network', x => [x.net]]], note:'A snapshot of public posts taken on 25 December 2026. LinkedIn shows only relative ages, so those dates are approximate.',
    card: x => item(out(x.url, x.net + ' post'), esc((x.approx ? 'About ' : '') + day(x.date)), para(x.text))},
  news: {name:'News', facets:[['Company', x => x.company ? [x.company] : []], ['Year', x => [x.date.slice(0,4)]], ['Publisher', x => [x.source]]], note:'Headlines from Google News searches for Kalaari, Vani Kola and each portfolio company. Some mention them only in passing.',
    card: x => item(out(x.url, x.title), esc(row(day(x.date), x.source, x.company)))}
};
const coName = id => (D.portfolio.find(p => p.id === id) || {}).name || id.replace(/-/g, ' ');
const hay = x => x._h ??= JSON.stringify(x).toLowerCase();
const match = (x, t) => t.every(w => hay(x).includes(w));
const terms = () => q.value.toLowerCase().split(/\s+/).filter(Boolean);
const route = () => { const h = location.hash.slice(1); return S[h] ? h : 'overview'; };

function overview() {
  const by = {}; D.portfolio.forEach(p => (by[(p.stage.match(/\d{4}/) || ['Year not stated'])[0]] ??= []).push(p));
  const yrs = Object.keys(by).sort((a, b) => (a[0] === 'Y') - (b[0] === 'Y') || b - a);
  const latest = [...D.news.slice(0, 6).map(x => [x, x.source, x.url]), ...D.newsletters.slice(0, 3).map(x => [x, x.source, x.url]), ...D.videos.slice(0, 4).map(x => [x, 'YouTube', 'https://www.youtube.com/watch?v=' + x.id])].sort((a, b) => b[0].date.localeCompare(a[0].date)).slice(0, 10);
  return `<h1>Twenty years of Kalaari Capital, in one place</h1><p class="lead">Kalaari is an early-stage venture capital firm in Bengaluru, founded in 2006 and led by Vani Kola. This index gathers its public record.</p>
  <ul class="nums">${Object.entries(S).map(([k, s]) => `<li><a href="#${k}"><b>${D[k].length}</b><span>${{portfolio:'companies listed', team:'team members', podcast:'podcast episodes', news:'headlines', social:'social posts'}[k] || s.name.toLowerCase()}</span></a></li>`).join('')}</ul>
  <h2>Portfolio by year of first investment</h2><p class="meta">Italic names are full exits.</p>
  <div class="years">${yrs.map(y => `<div><b>${esc(y === 'Year not stated' ? 'Undated' : y)}</b><span>${by[y].map(p => `<a class="${p.status === 'Exited' ? 'x' : ''}" href="#portfolio" data-find="${esc(p.name)}">${esc(p.name)}</a>`).join('')}</span></div>`).join('')}</div>
  <div class="cols"><section><h2>Latest</h2><ul class="list">${latest.map(([x, s, u]) => item(out(u, x.title), esc(row(day(x.date), s)))).join('')}</ul></section>
  <section><h2>Follow at the source</h2><ul class="list">${D.notes.profiles.map(p => item(out(p[2], p[0]), esc(p[1] + ', ' + day(D.notes.profiles_as_of)))).join('')}${item(out('https://kalaari.com', 'kalaari.com'), 'Official website')}${item(out('https://cxxo.kalaari.com', 'CXXO'), 'Seed initiative for women founder-CEOs')}${item(out('https://k20.kalaari.com', 'Kalaari at 20'), 'Anniversary site')}</ul></section></div>`;
}
function section(k) {
  const s = S[k], t = terms(); let v = D[k].filter(x => match(x, t));
  for (const [n, f] of s.facets) if (filt[n]) v = v.filter(x => f(x).includes(filt[n]));
  if (filt.sort === 'views') v = [...v].sort((a, b) => (b.views || 0) - (a.views || 0));
  const sel = s.facets.map(([n, f]) => { const c = {}; D[k].forEach(x => f(x).forEach(y => c[y] = (c[y] || 0) + 1)); const o = Object.entries(c).sort((a, b) => n === 'Year' ? b[0].localeCompare(a[0]) : b[1] - a[1]); return `<select aria-label="${n}" data-f="${n}"><option value="">${n}: all</option>${o.map(([y, m]) => `<option value="${esc(y)}"${filt[n] === y ? ' selected' : ''}>${esc(y)} (${m})</option>`).join('')}</select>`; }).join('');
  return `<h1>${s.name}</h1>${s.note ? `<p class="lead">${s.note}</p>` : ''}<div class="bar">${sel}${s.sorts ? `<select aria-label="Sort" data-f="sort"><option value="">Newest first</option><option value="views"${filt.sort ? ' selected' : ''}>Most viewed</option></select>` : ''}<span class="count" role="status">${v.length} of ${D[k].length}</span></div>
  ${v.length ? `<ul class="list ${s.two ? 'two' : ''}">${v.slice(0, shown).map(s.card).join('')}</ul>` : '<p class="empty">Nothing matches. Clear the search or a filter.</p>'}${v.length > shown ? '<button id="more">Show more</button>' : ''}${s.after && !t.length ? s.after() : ''}`;
}
function results() {
  const t = terms(), g = Object.keys(S).map(k => [k, D[k].filter(x => match(x, t))]).filter(x => x[1].length), n = g.reduce((a, x) => a + x[1].length, 0);
  return `<h1>${n} result${n === 1 ? '' : 's'}</h1>${n ? '' : '<p class="empty">Nothing matches. Try fewer words.</p>'}${g.map(([k, v]) => `<h2>${S[k].name} (${v.length})</h2><ul class="list ${S[k].two ? 'two' : ''}">${v.slice(0, 6).map(S[k].card).join('')}</ul>${v.length > 6 ? `<p><a href="#${k}" data-keep="1">See all ${v.length} in ${S[k].name}</a></p>` : ''}`).join('')}`;
}
function render() {
  const r = route(); $('#nav').innerHTML = [['overview', 'Overview'], ...Object.entries(S).map(([k, s]) => [k, s.name])].map(([k, n]) => `<a href="#${k}"${k === r ? ' aria-current="page"' : ''}>${n}</a>`).join('');
  main.innerHTML = r === 'overview' ? (terms().length ? results() : overview()) : section(r); document.title = (r === 'overview' ? '' : S[r].name + ' · ') + 'Kalaari atlas';
}
let keep = false;
document.addEventListener('click', e => {
  const a = e.target.closest('a'); if (e.target.id === 'more') { shown += PAGE; render(); return; }
  if (!a) return; if (a.dataset.keep) keep = true; if (a.dataset.find) { q.value = a.dataset.find; keep = true; if (route() === 'portfolio') { shown = PAGE; filt = {}; render(); } }
  if (a.getAttribute('href') === '#' + route() && !a.dataset.find) { q.value = ''; filt = {}; render(); }
});
document.addEventListener('change', e => { const f = e.target.dataset.f; if (f) { filt[f] = e.target.value; shown = PAGE; render(); main.querySelector(`[data-f="${f}"]`)?.focus(); } });
q.addEventListener('input', () => { shown = PAGE; render(); });
addEventListener('hashchange', () => { if (!keep) q.value = ''; keep = false; shown = PAGE; filt = {}; render(); scrollTo(0, 0); });
Promise.all(files.map(f => fetch(`data/${f}.json`, {cache:'no-cache'}).then(r => { if (!r.ok) throw Error(f); return r.json(); }).then(d => D[f] = d))).then(() => {
  D.videos.forEach(v => v.date ??= ''); D.social.forEach(v => v.date ??= '');
  for (const [id, n] of Object.entries(D.notes.company_notes)) { const p = D.portfolio.find(x => x.id === id); if (p) Object.assign(p, {status: n.status, note: n.note, noteUrl: n.url}); }
  const when = s => s ? new Date(s).toLocaleString('en-GB', {dateStyle:'medium', timeStyle:'short'}) : 'never';
  $('#status').innerHTML = `<p>Last checked ${esc(when(D.status.checked))}. ${Object.entries(D.status.sources).map(([n, s]) => esc(`${n}: ${s.error ? 'last attempt failed, last good ' : ''}${when(s.ok)}`)).join('; ')}. Social posts are a one-off snapshot.</p>`;
  render();
}).catch(e => { main.innerHTML = '<p class="empty">The data did not load. Reload the page to try again.</p>'; console.error(e); });
}
