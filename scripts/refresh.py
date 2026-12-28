#!/usr/bin/env python3
"""Refresh public Kalaari Capital data. Standard library only.
  refresh.py          feeds, plus the full crawl if the last good one is over 23 hours old
  refresh.py --full   feeds + full crawl of kalaari.com now
Existing items are kept, new ones merged in. A source that fails leaves old data untouched."""
import sys, re, json, html, time, os, datetime as dt, urllib.request, urllib.parse, email.utils as eu
import concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stories
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
NOW = dt.datetime.now(dt.timezone.utc)
CH = 'UCjsqP6vANGShF_x7r7DVQQA'

def get(u, tries=2):
    for i in range(tries):
        try:
            r = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (compatible; research-reader)', 'Accept-Language': 'en'})
            return urllib.request.urlopen(r, timeout=25).read().decode('utf-8', 'replace')
        except Exception as e:
            if i == tries - 1: raise
            time.sleep(12 if getattr(e, 'code', 0) == 429 else 2)
def load(n, d):
    p = os.path.join(ROOT, n + '.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else d
def save(n, d):
    with open(os.path.join(ROOT, n + '.json'), 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False, indent=0, sort_keys=True)
def text(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', html.unescape(h or '')))).replace('\u200d', '').strip()
def clip(s, n=240):
    s = re.sub(r'\s+', ' ', s or '').strip()
    return s if len(s) <= n else s[:n].rsplit(' ', 1)[0].rstrip(',.;:') + '…'
def day(s):
    try: return eu.parsedate_to_datetime(s).strftime('%Y-%m-%d')
    except Exception: return ''
def items(x): return re.findall(r'(?s)<item>(.*?)</item>', x)
def tag(x, k):
    m = re.search(rf'(?s)<{k}(?:\s[^>]*)?>(.*?)</{k}>', x)
    return re.sub(r'<!\[CDATA\[|\]\]>', '', m[1]).strip() if m else ''
def merge(name, new):
    old = {x['id']: x for x in load(name, [])}; n = 0
    for x in new:
        n += x['id'] not in old; old[x['id']] = {**old.get(x['id'], {}), **{k: v for k, v in x.items() if v not in ('', None)}}
    out = sorted(old.values(), key=lambda x: (x.get('date', ''), x['id']), reverse=True); save(name, out); return len(out), n

# ---------- feeds ----------
def podcast():
    out = []
    for it in items(get('https://feeds.buzzsprout.com/1261856.rss')):
        g = tag(it, 'guid'); d = tag(it, 'itunes:duration'); m = re.search(r'enclosure url="([^"]+?)(?:\.mp3)?"', it)
        out.append(dict(id=g, title=text(tag(it, 'title')), date=day(tag(it, 'pubDate')), sec=int(d) if d.isdigit() else 0, desc=clip(text(tag(it, 'description')), 260), url=m[1] if m else 'https://www.buzzsprout.com/1261856'))
    return merge('podcast', out)
def appearances():
    out, seen = [], set()
    for q in ('vani kola', 'kalaari capital'):
        for x in json.loads(get('https://itunes.apple.com/search?' + urllib.parse.urlencode(dict(term=q, entity='podcastEpisode', limit=200, country='in'))))['results']:
            if x.get('collectionName') == 'The Kalaari Podcast' or not re.search(r'kalaari|vani kola', x.get('trackName', ''), re.I): continue
            k = re.sub(r'\W+', '', x['trackName'].lower())
            if k in seen: continue
            seen.add(k)
            out.append(dict(id=k[:80], title=x['trackName'], show=x['collectionName'], date=x['releaseDate'][:10], sec=x.get('trackTimeMillis', 0) // 1000, url=x['trackViewUrl']))
    return merge('appearances', out)
def youtube():
    x = get(f'https://www.youtube.com/feeds/videos.xml?channel_id={CH}'); out = []
    for e in re.findall(r'(?s)<entry>(.*?)</entry>', x):
        i = tag(e, 'yt:videoId'); v = re.search(r'views="(\d+)"', e)
        o = dict(id=i, title=text(tag(e, 'title')), date=tag(e, 'published')[:10], views=int(v[1]) if v else None, desc=clip(text(tag(e, 'media:description'))))
        if '/shorts/' in e: o['kind'] = 'short'
        out.append(o)
    if not out: raise RuntimeError('empty feed')
    return merge('videos', out)
def substack(sub, name):
    out = [dict(id=tag(it, 'link'), title=text(tag(it, 'title')), date=day(tag(it, 'pubDate')), source=name, url=tag(it, 'link'), desc=clip(text(tag(it, 'description')), 260)) for it in items(get(f'https://{sub}.substack.com/feed'))]
    return merge('newsletters', out)
def medium():
    out = []
    for it in items(get('https://kalaari.medium.com/feed')):
        u = tag(it, 'link').split('?')[0]; out.append(dict(id=u, title=text(tag(it, 'title')), date=day(tag(it, 'pubDate')), source='Medium', url=u, desc=''))
    return merge('newsletters', out)
NEWSQ = ['"Kalaari Capital" when:30d', '"Vani Kola" when:30d']
NEWSALL = ['"Kalaari Capital" when:1y', '"Vani Kola"', '"Kalaari" CXXO'] + [f'"Kalaari Capital" after:{a} before:{b}' for a, b in (('2024-06-01', '2025-12-31'), ('2023-01-01', '2024-06-01'), ('2021-06-01', '2023-01-01'), ('2019-06-01', '2021-06-01'), ('2017-01-01', '2019-06-01'), ('2010-01-01', '2017-01-01'))]
# Names that are ordinary words, so a headline must also mention Kalaari.
VAGUE = {'swift', 'equilibrium', 'aeria', 'yourstory'}
def company_news(name):
    b = re.sub(r'\s*\(.*', '', name).strip(); out = []
    try: found = items(get('https://news.google.com/rss/search?' + urllib.parse.urlencode(dict(q=f'"{b}" "Kalaari"', hl='en-IN', gl='IN', ceid='IN:en'))))
    except Exception: return out
    for it in found:
        src = text(tag(it, 'source')); t = text(tag(it, 'title')); t = t[:-len(src) - 3] if src and t.endswith(' - ' + src) else t
        firm = re.search(r'kalaari|vani kola', t, re.I); hit = re.search(rf'(?<!\w){re.escape(b)}(?!\w)', t, re.I)
        if src in ('Tracxn', 'Kalaari Capital', 'yespress.io') or not (hit and b.lower() not in VAGUE or firm): continue
        k = re.sub(r'\W+', '', t.lower())[:90] + '|' + src
        x = dict(id=k, title=t, source=src, date=day(tag(it, 'pubDate')), url=tag(it, 'link'))
        if hit: x['company'] = name
        out.append(x)
    return out
def news(full=False):
    out, bad, qs = {}, 0, NEWSALL if full else NEWSQ
    for q in qs:
        try: found = items(get('https://news.google.com/rss/search?' + urllib.parse.urlencode(dict(q=q, hl='en-IN', gl='IN', ceid='IN:en'))))
        except Exception as e:
            bad += 1; print('  news query failed', q[:50], repr(e)[:60])
            if bad == len(qs): raise
            continue
        for it in found:
            src = text(tag(it, 'source')); t = text(tag(it, 'title')); t = t[:-len(src) - 3] if src and t.endswith(' - ' + src) else t
            if src in ('Tracxn', 'Kalaari Capital'): continue
            k = re.sub(r'\W+', '', t.lower())[:90] + '|' + src
            out[k] = dict(id=k, title=t, source=src, date=day(tag(it, 'pubDate')), url=tag(it, 'link'))
    if full:
        with cf.ThreadPoolExecutor(6) as ex:
            for got in ex.map(company_news, [p['name'] for p in load('portfolio', [])]):
                for x in got: out[x['id']] = {**x, **out.get(x['id'], {})}
    total = merge('news', list(out.values())); v = load('news', [])
    for x in v: x['topic'] = topic(x['title'])
    stories.enrich(v, get, 0); stories.group(v, load('briefs', [])); save('news', v)
    return total

# ---------- India VC news ----------
VCRSS = [('The Economic Times', 'https://economictimes.indiatimes.com/tech/funding/rssfeeds/78570550.cms', 1), ('The Economic Times', 'https://economictimes.indiatimes.com/tech/startups/rssfeeds/78570540.cms', 0), ('Entrackr', 'https://entrackr.com/rss', 0), ('Inc42', 'https://inc42.com/feed/', 0), ('YourStory', 'https://yourstory.com/feed', 0), ('TechCrunch', 'https://techcrunch.com/tag/india/feed/', 0)]
VCQ = ['India venture capital fund when:7d', 'India VC firm closes fund when:14d', 'Indian startup raises Series when:7d', 'India startup IPO DRHP when:7d', 'India startup funding week when:7d', 'site:inc42.com funding when:7d', 'site:entrackr.com when:7d', 'site:yourstory.com funding when:7d']
# Google News mixes in low-quality sites, so keep only known publishers.
VCPUB = re.compile(r'^(The )?(Economic Times|ET\w*( .*)?|Business Standard|Mint|Livemint|Moneycontrol.*|Inc42.*|Entrackr|YourStory.*|TechCrunch|VCCircle|Business Today|Forbes India|Fortune India|Hindu( ?BusinessLine)?|Financial Express|BW .*|Outlook Business|DealStreetAsia|Reuters|Bloomberg.*|CNBC.?TV18|NDTV.*|Hindustan Times|Times of India|Indian Express|Entrepreneur( India)?|Business ?World|AgFunderNews|The Ken)$', re.I)
VCREL = re.compile(r'\b(rais(es|ed|ing)|funding|funds?|venture|VCs?|investors?|invests?|seed|pre-seed|series [a-h]|IPOs?|DRHP|stake|valuation|unicorns?|acqui\w+|start-?ups?|shut\w*|block deal|LPs?)\b', re.I)
VCNOT = re.compile(r'mutual fund|hedge fund|\bETF|\bNFO\b|\bSIP\b|provident|pension fund|relief fund|horoscope|quiz|dividend|stocks? in news|stocks to (watch|buy)|share price|should you apply|stock holdings|^YourStory \||company profile', re.I)
TOPIC = [('Closures and disputes', r'shut\w*|winds? (up|down)|insolven\w*|bankrupt\w*|fraud|layoffs?|lays? off|probe|lawsuit|sues|FIR\b|troubles?|struggl\w*'),
    ('IPOs and exits', r'\bIPOs?\b|DRHP|listing|lists on|block deals?|\bexits?\b|stake sale|(sells?|offloads?|pares?) .*(stake|shares)|harvest|returning .*times|acqui(res?|red|sition|sitions)|buyback'),
    ('New funds', r'(clos\w*|launch\w*|rais\w*|float\w*|mark\w*|target\w*|announc\w*|set up|plans?).{0,60}\b(funds?|corpus)\b|\bfund (I|II|III|IV|V|VI|VII|VIII|IX)\b|first close|final close|maiden fund\b|debut fund\b|fund of funds'),
    ('People', r'steps? down|quits?|appoints?|elevated|elevates|promot(es|ed)|new partner|departs?|joins? .*(as |partner|capital|ventures)'),
    ('Market view', r'this week|weekly|roundup|recap|digest|report|year in review|funding (falls|dips|drops|rises|jumps|flat)|trends?|2027|VCs\b'),
    ('Policy', r'\bRBI\b|\bSEBI\b|govt|government|scheme|\btax\b|regulat\w+|SIDBI|DPIIT|\brules?\b'),
    ('Funding rounds', r'rais(es|ed|ing)|bags|nets|secures?|funding|\bseed\b|series [a-h]|backs|\bled by\b|invests?|leads .*round|valuation')]
def topic(t):
    # A company raising money "led by X Fund" is a round, not a new fund.
    if re.search(r'\b(raises?|raised|bags|nets|secures?)\b.*\b(led by|from|in (a )?(seed|pre-seed|series|funding|round))\b', t, re.I) and not re.search(r'\b(maiden|debut) fund\b|fund (I|V|X)+\b|\bcorpus\b', t, re.I): return 'Funding rounds'
    return next((n for n, p in TOPIC if re.search(p, t, re.I)), 'Other startup news')
def vcnews(full=False):
    firms = [(f['id'], f['name'], re.compile(f['match'])) for f in load('firms', [])]; out = {}
    def g(q): return 'https://news.google.com/rss/search?' + urllib.parse.urlencode(dict(q=q, hl='en-IN', gl='IN', ceid='IN:en'))
    jobs = [(None, g(q), 0) for q in VCQ + ([f'"{n}" when:60d' for _, n, _ in firms] if full else [])] + VCRSS
    def pull(j):
        try: return j, items(get(j[1]))
        except Exception as e: print('  vc feed failed', j[0] or urllib.parse.unquote_plus(j[1])[40:100], repr(e)[:80]); return j, []
    with cf.ThreadPoolExecutor(5) as ex: got = list(ex.map(pull, jobs))
    if not any(x for _, x in got): raise RuntimeError('every feed failed')
    for (src0, _, every), its in got:      # direct feeds come last, so their links win
        for it in its:
            src = src0 or text(tag(it, 'source')); t = text(tag(it, 'title')); t = t[:-len(src) - 3] if t.endswith(' - ' + src) else t
            hit = [i for i, _, p in firms if p.search(t)]; d = day(tag(it, 'pubDate'))
            if not (src0 or VCPUB.match(src)) or VCNOT.search(t) or not d or len(t) < 20: continue
            if not (every or hit or VCREL.search(t)): continue
            if not src0 and re.match(r'Reuters|Bloomberg|TechCrunch|DealStreet', src) and not (hit or re.search(r'India|Bengaluru|Mumbai|Delhi', t)): continue
            out[re.sub(r'\W+', '', t.lower())[:90]] = dict(id=re.sub(r'\W+', '', t.lower())[:90], title=t, source=src, date=d, url=tag(it, 'link') or tag(it, 'guid'), topic=topic(t), firms=hit)
    old = {x['id']: x for x in load('vcnews', [])}; n = len([k for k in out if k not in old])
    for k, x in out.items():
        if k in old and 'news.google.com' in x['url'] and 'news.google.com' not in old[k]['url']: x['url'], x['source'] = old[k]['url'], old[k]['source']
        if k in old: x['date'] = min(x['date'], old[k]['date'])
        old[k] = {**{f: old[k][f] for f in ('facts', 'sectors', 'read') if k in old and f in old[k]}, **x}
    cut = (NOW - dt.timedelta(days=120)).strftime('%Y-%m-%d')
    keep = sorted((x for x in old.values() if x['date'] >= cut and not VCNOT.search(x['title'])), key=lambda x: (x['date'], x['id']), reverse=True)[:1500]
    read = stories.enrich(keep, get); groups = stories.group(keep, load('briefs', [])); print(f'  {read} articles read, {groups} stories')
    save('vcnews', keep); return len(keep), n

# ---------- kalaari.com ----------
def lines(t):
    t = re.sub(r'(?s)<(script|style|svg|noscript)[^>]*>.*?</\1>', '', t); t = t[max(0, t.find('<body')):]
    t = re.sub(r'<img[^>]*src="([^"]*)"[^>]*>', r'\n[IMG \1]\n', t); t = re.sub(r'<a [^>]*href="([^"]*)"[^>]*>', r'\n[A \1]\n', t)
    return [l.strip() for l in html.unescape(re.sub(r'<[^>]+>', '\n', t)).split('\n') if l.strip() and l.strip() not in ('\u200d', '>')]
NAMES = {'activeai': 'Active.Ai', 'agnext': 'AgNext', 'articulus': 'Articulus Surgical', 'attero': 'Attero', 'bluestone': 'BlueStone', 'bytexl': 'byteXL', 'cashkaro': 'CashKaro', 'chara-motors': 'Chara Technologies', 'creditvidya-cred': 'CreditVidya (CRED)', 'curefit': 'Cult.fit (Cure.fit)', 'dream11': 'Dream11 (Dream Sports)', 'elasticrun': 'ElasticRun', 'eloelo': 'EloElo', 'healthplix': 'HealthPlix', 'herkey': 'HerKey', 'hirebound': 'HireBound', 'industrybuying': 'IndustryBuying', 'jb-air': 'JB Air', 'lxme': 'LXME', 'matters-ai': 'Matters.AI', 'medplus': 'MedPlus', 'mesh-defend': 'MeshDefend', 'nudgebee': 'NudgeBee', 'pascal-ai-labs': 'Pascal AI', 'pype-ai': 'Pype AI', 'resilience-ai': 'Resilience AI', 'resolve360': 'Resolve360', 'simplicontract': 'SimpliContract', 'skit-ai': 'Skit.ai', 'stanplus-redhealth': 'RED.Health (StanPlus)', 'superbryn': 'SuperBryn', 'swift': 'Swift', 'triple-tap': 'Triple Tap Games', 'werize': 'WeRize', 'yourstory': 'YourStory'}
JUNK = {'Subscribe to', 'Kalaari Newsletters', 'View previous editions', 'Read More', 'What the', 'No items found.', 'VENTURE FORWARD', 'Linkedin'}
def p_company(slug, t):
    N = [l for l in lines(t) if not l.startswith('[IMG')]; i = next((k for k, l in enumerate(N) if "What's Your Piitch" in l), 0); N = N[i + 1:]
    aft = lambda k: N[N.index(k) + 1] if k in N and N.index(k) + 1 < len(N) else ''
    st, fy, status = aft('Investing Stage & Year').replace('Pre=Seed', 'Pre-Seed'), aft('Founding Year'), aft('Status')
    if not re.fullmatch(r'(19|20)\d\d', fy): fy = ''
    j = N.index('Status') + 1 if 'Status' in N else 0
    if status not in ('Active', 'Exited', 'Partial Exit', 'Partially Exited'): status = ''
    else: j += 1
    e = N.index('Leadership') if 'Leadership' in N else j
    mid = [x for x in N[j:e] if not x.startswith('[A') and x not in JUNK]
    tags = [x for x in mid if len(x) < 26 and x != mid[-1]] if mid else []; rest = [x for x in mid if x not in tags]
    w = next((k for k, x in enumerate(N) if x.startswith('Why Did Kalaari')), None); fo, buf = [], []
    for x in (N[e + 1:w] if w else N[e + 1:e + 16]) if 'Leadership' in N else []:
        if x.startswith('[A'):
            if buf and buf[0] not in JUNK and len(buf[0]) < 45: fo.append(dict(name=buf[0], role=(buf[1] if len(buf) > 1 and len(buf[1]) < 60 else '')))
            buf = []
        elif x not in JUNK: buf.append(x)
        elif x in ('Subscribe to', 'What the', 'Read More'): break
    why = []
    for x in (N[w + 1:] if w else []):
        if x.startswith('[A') or x in JUNK: break
        why.append(x)
    web = next((x[3:-1] for x in N if x.startswith('[A http') and not re.search(r'kalaari|linkedin|//x\.com|twitter|webflow|instagram|youtube|peppersquare', x)), '')
    if rest and rest[-1] in ('ConsumerTech', 'DeepTech', 'B2B', 'AI/SaaS'): tags, rest = tags + rest[-1:], rest[:-1]
    seen = set(); tg = []
    for x in tags:
        x = {'AI/Saas': 'AI/SaaS', 'Coversational AI': 'Conversational AI', 'Fintech': 'FinTech', 'Edtech': 'EdTech', 'e-commerce': 'E-commerce', 'e-Commerce': 'E-commerce', 'Enterprise tech': 'Enterprise Tech'}.get(x, x)
        if x not in seen: seen.add(x); tg.append(x)
    return dict(id=slug, name=NAMES.get(slug, slug.replace('-', ' ').title()), stage=st, founded=fy, status=status.replace('Partially Exited', 'Partial Exit'), tags=tg, line=clip(rest[0], 130) if rest else '', desc=clip(rest[-1], 260) if rest else '', founders=fo, why=clip(' '.join(why), 300), web=web, url='https://kalaari.com/portfolio/' + slug)
def p_article(slug, t):
    N = [l for l in lines(t) if not l.startswith('[IMG')]; ti = re.search(r'<title>([^<]*)', t)
    d = next((x for x in N if re.fullmatch(r'[A-Z][a-z]+ \d{1,2}, 20\d\d', x)), ''); k = N.index(d) if d else 0
    kind = next((x for x in N[max(0, k - 4):k] if x in ('BLOG', 'PODCAST', 'REPORT', 'NEWSLETTER', 'NEWS', 'VIDEO', 'EVENT')), 'BLOG'); sec = next((x for x in N[max(0, k - 4):k] if x in ('PERSPECTIVE', 'CONVERSATIONS', 'EDITIONS', 'COMMUNITY')), '')
    m = re.search(r'(?s)blog-rich-text[^>]*>(.*?)</div>', t); b = text(m[1]) if m else ''
    return dict(id=slug, title=html.unescape(ti[1]).split('|')[0].strip() if ti else slug, date=dt.datetime.strptime(d, '%B %d, %Y').strftime('%Y-%m-%d') if d else '', kind=kind.title(), section=sec.title(), desc=clip(b, 260), url='https://kalaari.com/insights-from-the-frontlines/' + slug)
def p_person(slug, t):
    N = [l for l in lines(t) if not l.startswith('[IMG')]; o = dict(id=slug, url='https://kalaari.com/teams/' + slug)
    if 'Philosophy' in N: k = N.index('Philosophy'); o['name'], o['role'] = re.sub(r'\s+', ' ', N[k - 2]), N[k - 1]
    def sec(a):
        r = []
        for x in N[N.index(a) + 1:] if a in N else []:
            if x.startswith('[A') or x in ('Philosophy', 'Journey', 'Perspective', 'Lesson from my journey', 'GET IN TOUCH', 'Get in touch', 'Key'): break
            r.append(x)
        return ' '.join(r)
    o['desc'] = clip(sec('Journey') or sec('Philosophy'), 260); L = [x[3:-1] for x in N if re.match(r'\[A https://(www\.)?linkedin\.com/in/', x)]; o['linkedin'] = L[0] if L else ''
    o['deals'] = list(dict.fromkeys(x[14:-1] for x in N if x.startswith('[A /portfolio/'))); return o
def site():
    urls = re.findall(r'<loc>([^<]+)', get('https://kalaari.com/sitemap.xml')); jobs = []
    for u in urls:
        for pre, fn, nm in (('/portfolio/', p_company, 'portfolio'), ('/insights-from-the-frontlines/', p_article, 'articles'), ('/teams/', p_person, 'team')):
            if pre in u: jobs.append((u, u.rsplit('/', 1)[1], fn, nm))
    res = {'portfolio': [], 'articles': [], 'team': []}
    def run(j):
        try: return j[3], j[2](j[1], get(j[0]))
        except Exception as e: print('skip', j[0], repr(e)); return None
    with cf.ThreadPoolExecutor(6) as ex:
        for r in ex.map(run, jobs):
            if r: res[r[0]].append(r[1])
    order = {s: i for i, s in enumerate(dict.fromkeys(re.findall(r'href="/teams/([^"]+)"', get('https://kalaari.com/teams'))))}
    tot = 0
    for n, v in res.items():
        old = load(n, [])
        if len(v) < .7 * len(old) or not v: raise RuntimeError(f'{n}: only {len(v)} vs {len(old)} before')
        v.sort(key=(lambda x: order.get(x['id'], 999)) if n == 'team' else (lambda x: x['name'].lower()) if n == 'portfolio' else (lambda x: x['date']), reverse=n == 'articles'); save(n, v); tot += len(v)
    return tot, 0

def main():
    os.makedirs(ROOT, exist_ok=True); st = load('status', {'sources': {}}); st['sources'].pop('Newsletters and blog', None)
    # Scheduled runs can be late or skipped, so go by the age of the last good crawl, not the clock.
    last = st['sources'].get('kalaari.com', {}).get('ok', '')
    full = '--full' in sys.argv or last < (NOW - dt.timedelta(hours=23)).strftime('%Y-%m-%dT%H:%MZ')
    print('Full crawl' if full else 'Feeds only')
    jobs = [('Kalaari Podcast', podcast), ('Podcast guest spots', appearances), ('YouTube', youtube), ('Kalaari Perspective', lambda: substack('kalaari', 'The Kalaari Perspective')), ('DeepTech Dispatch', lambda: substack('kalaarideeptech', 'DeepTech Dispatch')), ('Medium', medium), ('News', lambda: news(full)), ('India VC news', lambda: vcnews(full))] + ([('kalaari.com', site)] if full else [])
    ok = 0
    for n, f in jobs:
        s = st['sources'].setdefault(n, {})
        try: s['total'], new = f(); s['ok'] = NOW.strftime('%Y-%m-%dT%H:%MZ'); s.pop('error', None); ok += 1; print(f'{n}: {s["total"]} total, {new} new')
        except Exception as e: s['error'] = clip(repr(e), 120); print(n, 'FAILED', repr(e))
    st['checked'] = NOW.strftime('%Y-%m-%dT%H:%MZ'); save('status', st)
    sys.exit(0 if ok else 1)
if __name__ == '__main__': main()
