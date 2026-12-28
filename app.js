{
const $ = s => document.querySelector(s), main = $('#main'), q = $('#q');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const href = u => /^https?:\/\//.test(u || '') ? esc(u) : '#';
const out = (u, t) => `<a href="${href(u)}" target="_blank" rel="noopener">${esc(t)}</a>`;
const day = d => d ? new Date(d + 'T00:00').toLocaleDateString('en-GB', {day:'numeric', month:'short', year:'numeric'}) : 'Date not shown';
const mins = s => s ? (s < 60 ? s + ' sec' : Math.round(s / 60) + ' min') : '';
const row = (...a) => a.filter(Boolean).join(' · ');
const files = ['portfolio','team','articles','videos','playlists','podcast','appearances','newsletters','social','news','notes','status','vcnews','firms','examples','briefs','reports','quotes'];
const D = {}, PAGE = 60; let shown = PAGE, filt = {};

const item = (title, meta, body = '', id = '') => `<li${id ? ` id="${esc(id)}"` : ''}><h3>${title}</h3><p class="meta">${meta}</p>${body}</li>`;
const para = t => t ? `<p>${esc(t)}</p>` : '';
const LINKF = {'Led by':1, 'Also in':1, Investor:1, Investors:1, Firm:1, Seller:1, Sellers:1};
const ORDER = ['Company','Amount','Round','Investor','Led by','Also in','Valuation','Raised so far','Money goes to','Founders','Based in'];
// Background for a story with no brief: the portfolio company or firm it is about, from data the site already holds.
function about(x) {
  const lo = z => z.toLowerCase(), p = x.k === 'news' && x.cos.length === 1 && D.portfolio.find(z => lo(z.name) === lo(x.cos[0]));
  if (p) return `<p class="meta">${find('portfolio', p.name)}: ${esc(p.line || p.desc || '')} ${p.stage ? 'Kalaari first invested at ' + esc(p.stage) + '.' : ''}</p>`;
  const f = x.k === 'vcnews' && x.firms.length === 1 && D.firms.find(z => z.id === x.firms[0]);
  return f ? `<p class="meta">${find('firms', f.name)}: ${esc(f.type.toLowerCase())}. ${f.fund ? 'Latest fund: ' + esc(f.fund) + '.' : ''}</p>` : '';
}
function story(x) {
  const b = x.b, f = {...(b ? b.facts : x.facts || {})}; if (!b && Object.keys(f).length === 1 && f.Company) delete f.Company;
  const E = Object.entries(f); if (!b) E.sort((a, z) => (ORDER.indexOf(a[0]) + 99) % 99 - (ORDER.indexOf(z[0]) + 99) % 99);
  const dl = E.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${LINKF[k] ? firmLinks(v) : esc(v)}</dd>`).join('');
  const co = ((b ? b.facts.Company : (x.facts || {}).Company) || '').replace(/ \(.*/, ''), back = co ? D.firms.filter(z => z.backed.some(y => y.toLowerCase() === co.toLowerCase())) : [];
  const past = co.length > 2 ? D[x.k].filter(y => y !== x && y.co && y.co === x.co).slice(0, 3) : [];
  const more = x.more.filter((y, i, a) => y.source !== x.source && a.findIndex(z => z.source === y.source) === i);
  return item(out(x.url, x.title), esc(row(day(x.date), x.source, x.topic)) + (x.firms && x.firms.length ? ' · ' + x.firms.map(i => find('firms', firmName(i))).join(', ') : ''),
    (b ? para(b.what) : '') + (b ? `<p class="say why"><strong>Why it matters:</strong> ${esc(b.why)}</p>` : '') + (dl ? `<dl>${dl}</dl>` : '') + (b ? '' : about(x)) +
    (back.length ? `<p class="meta">Backers on the VC firms page: ${back.map(z => find('firms', z.name)).join(', ')}</p>` : '') +
    (b && b.src.length ? `<p class="meta">Read more: ${b.src.map(z => out(z[1], z[0])).join(', ')}</p>` : '') +
    (more.length ? `<details><summary>${more.length} more ${more.length === 1 ? 'report' : 'reports'} of this story</summary><ul class="mini">${more.map(y => `<li>${out(y.url, y.title)} <span class="meta">${esc(y.source)}</span></li>`).join('')}</ul></details>` : '') +
    (past.length ? `<p class="meta">Also on ${esc(co)}</p><ul class="mini">${past.map(y => `<li>${out(y.url, y.title)} <span class="meta">${esc(day(y.date))}</span></li>`).join('')}</ul>` : ''));
}
function firmLinks(v) { let h = esc(v); D.firms.forEach(f => { const n = esc(f.name), s = n.replace(/ (Partners|Capital|Ventures|Venture Partners|Venture Partners India|India)$/, ''); const m = [n, s].find(z => z.length > 2 && new RegExp('(^|[ ,(])' + z.replace(/[.+()]/g, '\\$&') + '(?=$|[ ,;)])').test(h.replace(/<a.*?<\/a>/g, ''))); if (m) h = h.replace(m, `<a href="#firms" data-find="${n}">${m}</a>`); }); return h; }
// One entry per story: the lead headline, with the rest of the coverage under it.
function stories(k) {
  const B = Object.fromEntries(D.briefs.map(b => [b.id, b])), G = {}; D['all_' + k] = D[k];
  D[k].forEach(x => (G[x.g || x.id] ??= []).push(x));
  D[k] = Object.entries(G).map(([g, v]) => {
    const t = v.find(x => x.id === g) || v[0], b = v.map(x => x.brief && B[x.brief]).find(Boolean), f = b ? b.facts : t.facts || {}, n = Object.keys(f).filter(z => z !== 'Company').length;
    return {...t, k, b, more: v.filter(x => x !== t), co: (f.Company || f.Firm || '').toLowerCase().replace(/ \(.*/, ''), firms: [...new Set(v.flatMap(x => x.firms || []))], cos: [...new Set(v.map(x => x.company).filter(Boolean))], pubs: [...new Set(v.map(x => x.source))], level: b ? 'Full brief' : n > 1 ? 'Deal facts' : 'Headline only'};
  }).sort((a, b) => (k === 'vcnews' && (a.level === 'Headline only') - (b.level === 'Headline only')) || (k === 'news' && !!b.b - !!a.b) || b.date.localeCompare(a.date) || !!b.b - !!a.b || b.more.length - a.more.length);
}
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
  news: {name:'Kalaari news', two:1, big:1, facets:[['Detail', x => [x.level]], ['Company', x => x.cos], ['Year', x => [x.date.slice(0,4)]], ['Topic', x => [x.topic]], ['Publisher', x => x.pubs]], note:'Kalaari, Vani Kola and the portfolio companies in the press. Coverage of one event is grouped into one story. Many older stories have only a headline, because Google News links do not give the article. The biggest recent stories come first, with briefs written by hand on 28 December 2026.',
    card: story},
  vcnews: {name:'India VC news', two:1, big:1, facets:[['Topic', x => [x.topic]], ['Detail', x => [x.level]], ['Sector', x => x.sectors || []], ['Firm', x => x.firms.map(firmName)], ['Publisher', x => x.pubs]], note:'Funds, rounds, exits and people across Indian venture capital, from the last four months. Coverage of one event is grouped into one story. Stories with details come first, and headline-only ones follow. “Full brief” stories were written by hand on 28 December 2026. In the rest, deal facts are pulled from the articles automatically, so check the source before quoting one.',
    card: story},
  firms: {name:'VC firms', two:1, facets:[['Type', x => [x.type]], ['Company', x => x.backed]], note:'Who runs each firm, what it backs, its latest fund and one line worth remembering. Pick a company to see who backed it. Written on 28 December 2026 from firm websites and press reports. The headlines under each firm update by themselves.', after: whoBacked,
    card: x => { const n = D.vcnews.filter(v => v.firms.includes(x.id)).slice(0, 3); return item(out(x.url, x.name), esc(row(x.type, x.stage)) + (x.aka ? `<br>${esc(x.aka)}` : ''),
      para(x.focus) + (x.say ? `<p class="say">${esc(x.say)}</p>` : '') + `<dl>${[['Founded', x.since && esc(x.since)], ['People', x.people && esc(x.people)], ['Latest fund', x.fund && esc(x.fund) + ' ' + out(x.fundUrl, 'Source')], ['Known result', x.win && esc(x.win) + ' ' + out(x.winUrl, 'Source')], ['Backed', x.backed.length ? esc(x.backed.join(', ')) : 'Nothing disclosed yet']].filter(a => a[1]).map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join('')}</dl>` +
      (n.length ? `<p class="meta">In the news</p><ul class="mini">${n.map(v => `<li>${out(v.url, v.title)} <span class="meta">${esc(day(v.date))}</span></li>`).join('')}</ul>` : ''), x.id); }},
  reports: {name:'Reports', two:1, facets:[['Subject', x => [x.kind]], ['Publisher type', x => [x.size]], ['Covers', x => [x.region]]], note:'Venture and fintech reports published in 2026, from large and small consulting firms, plus a few from funds, industry bodies and data companies. Checked on 28 December 2026.',
    card: x => item(out(x.url, x.title), esc(row(x.by, x.when, x.region)), para(x.what) + `<p class="say why">${esc(x.use)}</p><p class="meta">${esc(x.access)}${x.alt ? ' · ' + out(x.alt[1], x.alt[0]) : ''}</p>`)},
  quotes: {name:'VC quotes', two:1, facets:[['Topic', x => [x.topic]], ['Investor', x => [x.who]], ['From', x => [x.region]]], note:'Well-known lines and ideas from Indian and global investors, with what each one means and when to use it. Lines in quotation marks are the investor’s exact words. The rest put the idea in our words, so open the source before quoting them. Written on 28 December 2026.',
    card: x => item(x.form.startsWith('Exact') ? `“${esc(x.line)}”` : esc(x.line), esc(row(x.who, x.firm)) + `<br>${esc(x.form)}`, para(x.means) + `<p class="say why">${esc(x.use)}</p><p class="meta">${out(x.url, x.source)}</p>`)},
  examples: {name:'VC examples', two:1, facets:[['Point', x => [x.point]], ['Firm', x => (x.firms || []).map(firmName)]], note:'Real Indian deals, each filed under the point it proves. Return multiples come from press reports and usually cover only the shares sold, not the whole investment.',
    card: x => item(esc(x.title), esc(x.point), para(x.what) + `<p class="say">${esc(x.lesson)}</p><p class="meta">${out(x.url, x.source)}${x.firms ? ' · ' + x.firms.map(i => find('firms', firmName(i))).join(', ') : ''}</p>`)}
};
const NAV = [...new Set(['portfolio', 'team', 'news', 'vcnews', 'firms', 'examples', 'quotes', 'reports', ...Object.keys(S)])];
const find = (k, t) => `<a href="#${k}" data-find="${esc(t)}">${esc(t)}</a>`;
const firmName = i => (D.firms.find(f => f.id === i) || {}).name || i;
function whoBacked() {
  const m = {}; D.firms.forEach(f => f.backed.forEach(b => (m[b] ??= []).push(f)));
  const v = Object.entries(m).filter(x => x[1].length > 1).sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0]));
  return `<h2>Companies with more than one of these backers</h2><p class="meta">Only the firms on this page are counted.</p><div class="years wide">${v.map(([b, f]) => `<div><b>${esc(b)}</b><span>${f.map(x => find('firms', x.name)).join('')}</span></div>`).join('')}</div>`;
}
const coName = id => (D.portfolio.find(p => p.id === id) || {}).name || id.replace(/-/g, ' ');
const hay = x => x._h ??= JSON.stringify(x).toLowerCase();
const match = (x, t) => t.every(w => hay(x).includes(w));
const terms = () => q.value.toLowerCase().split(/\s+/).filter(Boolean);
const route = () => { const h = location.hash.slice(1); return S[h] ? h : 'overview'; };

function overview() {
  const by = {}; D.portfolio.forEach(p => (by[(p.stage.match(/\d{4}/) || ['Year not stated'])[0]] ??= []).push(p));
  const yrs = Object.keys(by).sort((a, b) => (a[0] === 'Y') - (b[0] === 'Y') || b - a);
  const latest = [...D.news.slice(0, 6).map(x => [x, x.source, x.url]), ...D.newsletters.slice(0, 3).map(x => [x, x.source, x.url]), ...D.videos.slice(0, 4).map(x => [x, 'YouTube', 'https://www.youtube.com/watch?v=' + x.id])].sort((a, b) => b[0].date.localeCompare(a[0].date)).slice(0, 10);
  return `<h1>Twenty years of Kalaari Capital, in one place</h1><p class="lead">Kalaari is an early-stage venture capital firm in Bengaluru, founded in 2006 and led by Vani Kola. This index gathers its public record, with a study guide to the wider Indian venture market.</p>
  <ul class="nums">${Object.entries(S).map(([k, s]) => `<li><a href="#${k}"><b>${D[k].length}</b><span>${{portfolio:'companies listed', team:'team members', podcast:'podcast episodes', news:'news stories', social:'social posts', vcnews:'India VC stories', reports:'2026 reports', firms:'Indian VC firms', examples:'deals to quote', quotes:'VC quotes'}[k] || s.name.toLowerCase()}</span></a></li>`).join('')}</ul>
  <h2>Portfolio by year of first investment</h2><p class="meta">Italic names are full exits.</p>
  <div class="years">${yrs.map(y => `<div><b>${esc(y === 'Year not stated' ? 'Undated' : y)}</b><span>${by[y].map(p => `<a class="${p.status === 'Exited' ? 'x' : ''}" href="#portfolio" data-find="${esc(p.name)}">${esc(p.name)}</a>`).join('')}</span></div>`).join('')}</div>
  <div class="cols"><section><h2>Indian VC today</h2><ul class="list">${D.vcnews.filter(x => x.b && x.b.id.slice(0, 3) !== 'mkt').slice(0, 6).map(x => item(out(x.url, x.title), esc(row(day(x.date), x.source)), para(x.b.why))).join('')}</ul><p><a href="#vcnews">All India VC news</a></p></section>
  <section><h2>Deals to quote</h2><ul class="list">${D.examples.filter((x, i, a) => a.findIndex(y => y.point === x.point) === i).slice(0, 4).map(x => item(esc(x.title), esc(x.point), para(x.lesson))).join('')}</ul><p><a href="#examples">All examples</a> · <a href="#quotes">VC quotes</a> · <a href="#firms">VC firms</a> · <a href="#reports">Reports</a></p></section></div>
  <div class="cols"><section><h2>Latest from Kalaari</h2><ul class="list">${latest.map(([x, s, u]) => item(out(u, x.title), esc(row(day(x.date), s)))).join('')}</ul></section>
  <section><h2>Follow at the source</h2><ul class="list">${D.notes.profiles.map(p => item(out(p[2], p[0]), esc(p[1] + ', ' + day(D.notes.profiles_as_of)))).join('')}${item(out('https://kalaari.com', 'kalaari.com'), 'Official website')}${item(out('https://cxxo.kalaari.com', 'CXXO'), 'Seed initiative for women founder-CEOs')}${item(out('https://k20.kalaari.com', 'Kalaari at 20'), 'Anniversary site')}</ul></section></div>`;
}
function section(k) {
  const s = S[k], t = terms(); let v = D[k].filter(x => match(x, t));
  for (const [n, f] of s.facets) if (filt[n]) v = v.filter(x => f(x).includes(filt[n]));
  if (k === 'firms' && t.length) v = [...v].sort((a, b) => match({name: b.name}, t) - match({name: a.name}, t));
  if (filt.sort === 'views') v = [...v].sort((a, b) => (b.views || 0) - (a.views || 0));
  const sel = s.facets.map(([n, f]) => { const c = {}; D[k].forEach(x => f(x).forEach(y => c[y] = (c[y] || 0) + 1)); const o = Object.entries(c).sort((a, b) => n === 'Year' ? b[0].localeCompare(a[0]) : b[1] - a[1] || a[0].localeCompare(b[0])); return `<select aria-label="${n}" data-f="${n}"><option value="">${n}: all</option>${o.map(([y, m]) => `<option value="${esc(y)}"${filt[n] === y ? ' selected' : ''}>${esc(y)} (${m})</option>`).join('')}</select>`; }).join('');
  return `<h1>${s.name}</h1>${s.note ? `<p class="lead">${s.note}</p>` : ''}<div class="bar">${sel}${s.sorts ? `<select aria-label="Sort" data-f="sort"><option value="">Newest first</option><option value="views"${filt.sort ? ' selected' : ''}>Most viewed</option></select>` : ''}<span class="count" role="status">${v.length} of ${D[k].length}</span></div>
  ${v.length ? `<ul class="list ${s.two ? 'two' : ''}${s.big ? ' big' : ''}">${v.slice(0, shown).map(s.card).join('')}</ul>` : '<p class="empty">Nothing matches. Clear the search or a filter.</p>'}${v.length > shown ? '<button id="more">Show more</button>' : ''}${s.after && !t.length ? s.after() : ''}`;
}
function results() {
  const t = terms(), g = Object.keys(S).map(k => [k, D[k].filter(x => match(x, t))]).filter(x => x[1].length), n = g.reduce((a, x) => a + x[1].length, 0);
  return `<h1>${n} result${n === 1 ? '' : 's'}</h1>${n ? '' : '<p class="empty">Nothing matches. Try fewer words.</p>'}${g.map(([k, v]) => `<h2>${S[k].name} (${v.length})</h2><ul class="list ${S[k].two ? 'two' : ''}">${v.slice(0, 6).map(S[k].card).join('')}</ul>${v.length > 6 ? `<p><a href="#${k}" data-keep="1">See all ${v.length} in ${S[k].name}</a></p>` : ''}`).join('')}`;
}
function render() {
  const r = route(); $('#nav').innerHTML = [['overview', 'Overview'], ...NAV.map(k => [k, S[k].name])].map(([k, n]) => `<a href="#${k}"${k === r ? ' aria-current="page"' : ''}>${n}</a>`).join('');
  const cur = $('#nav [aria-current]'); if (cur) $('#nav').scrollLeft = cur.offsetLeft - $('#nav').offsetLeft - 16;
  main.innerHTML = r === 'overview' ? (terms().length ? results() : overview()) : section(r); document.title = (r === 'overview' ? '' : S[r].name + ' · ') + 'Kalaari atlas';
}
let keep = false;
document.addEventListener('click', e => {
  const a = e.target.closest('a'); if (e.target.id === 'more') { shown += PAGE; render(); return; }
  if (!a) return; if (a.dataset.keep) keep = true; if (a.dataset.find) { q.value = a.dataset.find; keep = true; if ('#' + route() === a.getAttribute('href')) { shown = PAGE; filt = {}; render(); scrollTo(0, 0); } }
  if (a.getAttribute('href') === '#' + route() && !a.dataset.find) { q.value = ''; filt = {}; render(); }
});
document.addEventListener('change', e => { const f = e.target.dataset.f; if (f) { filt[f] = e.target.value; shown = PAGE; render(); main.querySelector(`[data-f="${f}"]`)?.focus(); } });
q.addEventListener('input', () => { shown = PAGE; render(); });
addEventListener('hashchange', () => { if (!keep) q.value = ''; keep = false; shown = PAGE; filt = {}; render(); scrollTo(0, 0); });
Promise.all(files.map(f => fetch(`data/${f}.json`, {cache:'no-cache'}).then(r => { if (!r.ok) throw Error(f); return r.json(); }).then(d => D[f] = d))).then(() => {
  stories('news'); stories('vcnews');
  D.videos.forEach(v => v.date ??= ''); D.social.forEach(v => v.date ??= '');
  for (const [id, n] of Object.entries(D.notes.company_notes)) { const p = D.portfolio.find(x => x.id === id); if (p) Object.assign(p, {status: n.status, note: n.note, noteUrl: n.url}); }
  const when = s => s ? new Date(s).toLocaleString('en-GB', {dateStyle:'medium', timeStyle:'short'}) : 'never';
  $('#status').innerHTML = `<p>Last checked ${esc(when(D.status.checked))}. ${Object.entries(D.status.sources).map(([n, s]) => esc(`${n}: ${s.error ? 'last attempt failed, last good ' : ''}${when(s.ok)}`)).join('; ')}. Social posts are a one-off snapshot.</p>`;
  render();
}).catch(e => { main.innerHTML = '<p class="empty">The data did not load. Reload the page to try again.</p>'; console.error(e); });
}
