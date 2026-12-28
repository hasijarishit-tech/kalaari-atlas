"""Turns headlines into stories: pulls out deal facts, groups coverage of one event, attaches hand-written briefs.
Only facts (names, amounts, dates) are stored from an article, never its sentences."""
import re, json, html, datetime as dt, concurrent.futures as cf
AMT = r'(?:US\s?\$|\$|USD\s?|Rs\.?\s?|₹\s?|INR\s?)(?:\d[\d,]*(?:\.\d+)?(?:\s?-\s?\d[\d,]*(?:\.\d+)?)?\s?-?(?:lakh crore|crore|cr\b|million|mn\b|billion|bn\b|lakh|k\b|m\b|b\b)|\d{1,3}(?:,\d{2,3})+)'
DEAL = re.compile(r'\b(?:rais\w+|bags|nets|secur\w+|lands|gets|garners|receives|snags|invests?|leads?|co-leads?|backs?|funding|round|picks up stake|buys stake)\b', re.I)
ROUNDUP = re.compile(r'^(?:Tech3|MCTech3|Funding Wrap|ETtech Deals|Funding and|From .+ To .+Raised|\(?Weekly)|(?:and|&) more\b|this week|roundup', re.I)
STOP = {'startup', 'startups', 'brand', 'platform', 'maker', 'company', 'firm', 'app', 'provider', 'arm', 'parent', 'unicorn', 'retailer', 'lender', 'insurer', 'exclusive:', 'decoding:', 'update]', 'ipo:', 'infra', 'major', 'giant', 'fintech', 'edtech', 'healthtech', 'agritech', 'proptech', 'spacetech', 'deeptech', 'chain', 'player', 'marketplace', 'solution', 'solutions', 'business', 'studio', 'label', 'manufacturer', 'saas', 'd2c', 'ai', 'ev', 'the', 'how', 'why', 'india’s', "india's", 'after'}
VERB = r'(?:raises?|raised|bags|nets|secures?|secured|lands|gets|closes|snags|mops|picks up|files|shuts|sells|acquires|receives|garners|to raise|in talks|eyes|marks|launches|hits|turns|lists)\b'
SECT = [('Fintech', r'fintech|lending|payments?\b|insur|wealth|stockbrok|\bNBFC|bank|loans?\b|credit'), ('AI', r'\bAI\b|artificial intelligence|machine learning'), ('Defence and space', r'defen[cs]e|drones?\b|space ?tech|satellite|rocket|aerospace'), ('Health', r'health|medical|clinic|pharma|biotech|diagnos|wellness|hospital'), ('Consumer brands', r'\bD2C\b|direct-to-consumer|skincare|apparel|fashion|jewel|kitchen|cookware|beverage|ice cream|snack|personal care|homecare|pet ?care|luggage|toys?\b|perfume|fragrance|appliances'), ('Commerce and logistics', r'e-?commerce|quick.commerce|logistics|warehous|supply chain|marketplace|grocery'), ('EV and energy', r'electric (?:two|three|vehicle|scooter|bus)|\bEVs?\b|batter(?:y|ies)|solar|climate|energy|cleantech|fusion'), ('Software', r'\bSaaS\b|software|cybersecurity|cloud|enterprise tech|automation'), ('Deeptech', r'deep-?tech|semiconductor|robotics?|quantum|chips?\b'), ('Education', r'ed-?tech|education|learning platform|upskilling'), ('Food and farming', r'agri|farm|foodtech|restaurant|dairy|\bmeat\b'), ('Media and gaming', r'gaming|microdrama|micro-drama|content platform|entertainment'), ('Property and travel', r'proptech|real estate|co-?living|hospitality|travel')]
USE = [('hiring', r'\bhir(?:e|ing)|expand(?:ing)? (?:its |the )?(?:\w+ )?teams?|strengthen(?:ing)? (?:its |the )?(?:\w+ ){0,3}team'), ('product and R&D', r'product (?:development|innovation)|research and development|R&D|new products|product portfolio'), ('technology', r'technology|\bAI\b|tech stack|engineering|platform'), ('manufacturing', r'manufactur|factory|plant and machinery|production'), ('new markets', r'new (?:markets|cities|states|geograph)|international|overseas|global expansion|footprint|expand (?:into|its presence)'), ('stores', r'offline|stores?\b|retail'), ('marketing', r'brand(?:ing| building| presence)|marketing'), ('supply and distribution', r'distribution|supply chain|cold chain'), ('working capital', r'working capital'), ('lending', r'loan book|on-lending|lending operations')]
NAME = r"[A-Z0-9][\w&.'’\-]*(?:\s(?:(?:of|and|for|de)\s)?[A-Z0-9][\w&.'’\-]*){0,5}"

def tidy(a):
    a = re.sub(r'\s*-\s*(?=\d)', '-', re.sub(r'\s+', ' ', a)).strip(' .,-'); a = re.sub(r'^(?:Rs\.?|INR|₹)\s?', '₹', a); a = re.sub(r'^(?:USD|US\s?\$|\$)\s?', '$', a)
    a = re.sub(r'(?<=\d)\s?-?(?:cr|crore)$', ' crore', a, flags=re.I); a = re.sub(r'(?<=\d)\s?-?(?:mn|m|million)$', ' million', a, flags=re.I); a = re.sub(r'(?<=\d)\s?-?(?:bn|b|billion)$', ' billion', a, flags=re.I)
    return a
def company(t):
    if ROUNDUP.search(t): return ''
    t = re.sub(r'^(?:Exclusive|Decoding|Breaking|\[?Update\]?|Tech3 \||[A-Z]\w+ IPO)\s*:?\s*', '', t)
    m = re.search(r'\b(?:invests?|backs?|leads?|co-leads?|commits)\b.*?\b(?:in|into)\b\s(.+)', t)
    if m and re.search(r'\b(?:round|funding|investment|crore|cr|mn|million|stake|seed|invests?)\b', t, re.I) and not re.search(r'\b' + VERB, t[:m.start()], re.I):
        z = re.sub(r"^.*?[’']s\s", '', m[1]) if re.match(r"(?:[A-Z][\w.]+\s){0,2}[A-Z]\w+[’']s\s", m[1]) else m[1]
        z = re.sub(r'^.*\b(?:startup|brand|platform|company|maker|toy-maker|firm)\s(?=[A-Z0-9a-z])', '', z); k = re.match(NAME, z)
        c = re.sub(r"\s(?:To|For|As|At|In|With|And|From|On)\b.*", '', k[0]) if k else ''
        if c and c.lower() not in STOP and not re.match(r'(?:Series|Seed|Pre|Fresh|First|India|Rs|FY|\d+-)', c): return c
    m = re.search(r'\s' + VERB, t, re.I)
    if not m: return ''
    w, got = t[:m.start()].split(), []
    for x in reversed(w):
        if not re.match(r'[A-Z0-9]', x) and not (len(w) == 1 or x == w[-1] and re.match(r'[a-z]+[A-Z0-9]|slice|boAt|ixigo', x)): break
        if re.search(r"(?:-(?:based|backed|led|focused|owned|bound|run|tech)|['’]s|,|:)$", x, re.I) or x.lower() in STOP: break
        got.insert(0, x)
        if len(got) == 4: break
    c = ' '.join(got).strip(' "“”‘’'); return c if 1 < len(c) < 45 and not re.match(r'\d+-|\d+$', c) and not re.fullmatch(r'(?:This|These|Indian?|Startup|Funding|Weekly|Here|What|Who|\d+)(?: .*)?', c, re.I) else ''
def names(s):
    s = re.split(r'\s(?:along with|as well as|at a|valuing|to (?:expand|scale|build|help)|said|which|who|through its|in a|the investment arm)\b|\.\s|;', s)[0]
    out = []
    for x in re.split(r',\s*(?:and\s)?|\sand\s|\s&\s(?=[A-Z])', s):
        x = re.sub(r'^(?:the |existing |new |its |also |investors?\b|backers?\b|venture capital firm |private equity firm |investment firm |early |other |by |from |entrepreneur |actor |comedian |CEO |chief executive |angel investors? )+', '', x.strip(), flags=re.I).strip(' .')
        x = re.sub(r'^(?:[\w-]+-based |[a-z][\w-]* )+(?=[A-Z0-9])', '', x)
        if re.fullmatch(NAME, x) and len(x) < 42 and x.lower() not in STOP and len(x) > 1 and not re.match(r'(?:CEO|Founder|Former|Series|The company|Rs|Founded|This|It|FY|US\$)', x): out.append(x)
    return ', '.join(dict.fromkeys(out[:9]))
def facts(t, body='', deal=True):
    f, b = {}, re.sub(r'\bpi Ventures', 'Pi Ventures', body[:3800]); t = re.sub(r'\bpi Ventures', 'Pi Ventures', t)
    c = company(t)
    if c: f['Company'] = c
    if not c or not DEAL.search(t) or re.search(r'multi-year|contract', t, re.I): return f if re.search(r'IPO|DRHP|acqui|shut|sells?|merge', t, re.I) else {}
    if deal:
        m = re.match(r'(' + NAME + r')\s(?:leads?|co-leads?|invests?|backs?)\b', t)
        if m and m[1] != c: f['Investor'] = m[1]
        m = re.search(AMT, t, re.I) or re.search(r'(?:rais|secur|bag|invest|clos)\w*[^.]{0,60}?(' + AMT + ')', b)
        if m and re.search(r'\d', m[0]): f['Amount'] = tidy(m[1] if m.lastindex else m[0])
        m = re.search(r'\b(pre-seed|seed|pre-series [a-h]\d?|series [a-h]\d?|bridge)\b(?:\s(?:funding|round|extension|investment))?', t, re.I) or re.search(r'\b(pre-seed|seed|pre-series [a-h]\d?|series [a-h]\d?|bridge)\s(?:funding |investment |financing )?(?:round|funding|extension)', b[:900], re.I)
        if m: f['Round'] = re.sub(r'\b(series|pre) ?-?', lambda k: k[0].capitalize(), m[1].lower()).replace('Pre-series', 'Pre-Series'); f['Round'] = re.sub(r'([Ss]eries) ([a-h])', lambda k: 'Series ' + k[2].upper(), f['Round'][0].upper() + f['Round'][1:])
        m = re.search(r'(?:led|co-led) by ([^.;]{3,140})', b[:1500]) or re.search(r'(?:led|co-led) by (.{3,90})', t, re.I)
        if m:
            n = names(re.split(r',?\s(?:with|to|as|at|in|for|on|after)\s', m[1], flags=re.I)[0])
            if n: f['Led by'] = n
        m = re.search(r'participation (?:of|from) ([^.;]{3,260})|([A-Z][^.;]{3,200}?) (?:also|and others) (?:participated|joined)', b[:2500])
        if m:
            n = names(m[1] or m[2]); lead = f.get('Led by', ''); n = ', '.join(x for x in n.split(', ') if x and x not in lead)
            if n: f['Also in'] = n
        for z in re.split(r'(?<=[a-z\d)])\.\s?(?=[A-Z])', t + '. ' + b):
            if re.search(r'previous|earlier|last (?:raised|valued)|market|industry|sector|unicorn|by 20[23]\d', z, re.I): continue
            m = re.search(r'(?:valuing|valued?s?|valuation)\b[^.;]{0,60}?\b(?:at|to|of|around|about|over)\s(?:\w+\s){0,3}?(' + AMT + ')', z, re.I) or re.search('(?:at|to) (?:a |an )?(?:\w+ ){0,2}(' + AMT + r')(?: \([^)]*\))? (?:\w+[- ]){0,2}valuation', z, re.I)
            if m and tidy(m[1]) != f.get('Amount'): f['Valuation'] = tidy(m[1]) + ', reported'; break
        m = re.search(r'total (?:funding|capital|raise|institutional funding)[^.;]{0,50}?(?:to|at|of)\s(?:about |approximately |over |around |nearly )?(' + AMT + ')', b, re.I)
        if m and tidy(m[1]) != f.get('Amount'): f['Raised so far'] = tidy(m[1])
        m = re.search(r'(?:funds?|capital|proceeds|money|investment|cash)[^.]{0,40}(?:will|to be|would|plans?)[^.]{5,420}\.|will (?:use|deploy|utili[sz]e)[^.]{5,420}\.', b)
        if m:
            u = [n for n, p in USE if re.search(p, m[0], re.I)][:4]
            if u: f['Money goes to'] = ', '.join(u)
    if 'Led by' in f: f.pop('Investor', None)
    m = re.search(r'(?:\b(?:Co-founded|Founded)|(?:was|were) (?:co-)?founded)\b(?: in (?:\w+ )?(\d{4}))?(?: (?:last year|earlier this year))?,? by ([^.;]{4,130})', b)
    if m:
        n = names(re.split(r',\s(?:is|the|which|' + re.escape(c or '~') + r')\b|\sin\s(?:\w+\s)?\d{4}', m[2])[0]); y = m[1] or (re.search(r'\bin (?:\w+ )?(\d{4})', m[2]) or [0, ''])[1]
        n = ', '.join(x for x in n.split(', ') if ' ' in x and not re.search(r'Capital|Ventures|Partners|\bAI$|IIT|IIM', x))
        if n: f['Founders'] = n + (', ' + y if y else '')
    m = re.search(r'\b(Bengaluru|Bangalore|Mumbai|Gurugram|Gurgaon|Delhi|New Delhi|Noida|Hyderabad|Chennai|Pune|Ahmedabad|Jaipur|Kolkata|Kochi|Indore|San Francisco|Singapore)[- ](?:based|headquartered)', b[:90]) or re.search(r'\bThe (Bengaluru|Mumbai|Gurugram|Gurgaon|Delhi|Noida|Hyderabad|Chennai|Pune|Ahmedabad|Jaipur|Kolkata)-(?:based|headquartered) (?:company|startup|firm|brand)', b)
    if m: f['Based in'] = {'Bangalore': 'Bengaluru', 'Gurgaon': 'Gurugram', 'New Delhi': 'Delhi'}.get(m[1], m[1])
    return f
def sectors(s): return [n for n, p in SECT if re.search(p, s, re.I)][:3]

READ = re.compile(r'https?://(?:[\w-]+\.)*(?:entrackr\.com|economictimes\.indiatimes\.com|inc42\.com)/')
def article(h):
    m = re.search(r'"articleBody"\s*:\s*"((?:[^"\\]|\\.)*)"', h)
    if not m: return ''
    try: b = json.loads('"' + m[1] + '"', strict=False)
    except ValueError: return ''
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', html.unescape(b)))).strip()
def enrich(items, get, cap=60):
    """Read new articles once; keep only facts. Older items keep what was found before."""
    todo = [x for x in items if READ.match(x['url']) and not x.get('read')][:cap]
    def one(x):
        try: return x, article(get(x['url'], 1))
        except Exception: return x, None
    with cf.ThreadPoolExecutor(5) as ex:
        for x, b in ex.map(one, todo):
            if b is None: continue
            x['read'] = 1; x['facts'] = facts(x['title'], b, x['topic'] in ('Funding rounds', 'Other startup news')); x['sectors'] = sectors(x['title'] + ' ' + b[:700])
    for x in items:
        if not x.get('read'): x['facts'] = facts(x['title'], '', x['topic'] in ('Funding rounds', 'Other startup news')); x['sectors'] = sectors(x['title'])
    return len(todo)
def norm(c): return re.sub(r'\W|(?:technologies|labs|india|capital|ventures|partners|bikes|consumer)$', '', re.sub(r'\s(?:technologies|labs|india|consumer|bikes)$', '', c.lower()))
def group(items, briefs, days=10):
    """Sets x['g'] to the id of the story each headline belongs to, and x['brief'] on its lead headline."""
    B = [(b, re.compile(b['match'], re.I)) for b in briefs]; G, last = {}, {}
    for x in sorted(items, key=lambda x: (x['date'], x['id'])):
        x.pop('g', None); x.pop('brief', None)
        b = next((b for b, p in B if b['from'] <= x['date'] <= b['to'] and p.search(x['title']) and (b['id'][:3] == 'mkt' or not ROUNDUP.search(x['title']))), None)
        if b: G.setdefault('b:' + b['id'], []).append(x); continue
        c = norm(x.get('facts', {}).get('Company', '')); kind = {'Funding rounds': 'r', 'Other startup news': 'r'}.get(x.get('topic', ''), x.get('topic', ''))
        if len(c) < 3: G['x:' + x['id']] = [x]; continue
        c = next((o.split('|')[0] for o in last if o.endswith('|' + kind) and min(len(c), len(o.split('|')[0])) > 5 and (o.startswith(c) or c.startswith(o.split('|')[0]))), c)
        k = c + '|' + kind; d = dt.date.fromisoformat(x['date'])
        if k not in last or (d - last[k][1]).days > days: last[k] = ('c:' + k + x['date'], d)
        else: last[k] = (last[k][0], d)
        G.setdefault(last[k][0], []).append(x)
    for k, v in G.items():
        top = max(v, key=lambda x: (bool(x.get('read')), len(x.get('facts', {})), 'news.google' not in x['url'], -int(x['date'].replace('-', ''))))
        for x in v: x['g'] = top['id']
        if k[:2] == 'b:': top['brief'] = k[2:]
    return len(G)
