# 물길 지도 회사의 큰 소식 훑기 (2026-12-05 해기 "삼성전자 모덱서스 인수했던데 이런 건 왜 없지 · 왜 공부에 안 나왔지 · 고쳐").
# Claude를 부르지 않는다(사용량 0). 무료 뉴스 목록만 읽는다:
#   미국 종목 = 야후 파이낸스 종목별 RSS, 한국 종목 = 구글 뉴스 RSS(회사 이름 여러 개를 OR로 묶어 한 번에)
# 제목에 인수·합병·대형 계약·실적 경고 같은 말이 있는 것만 남겨 public/trend/flows_news.json에 쌓는다(14일).
# flow_study.py는 '공부한 뒤에 나온 큰 소식'이 있는 물길을 다음 공부 맨 앞에 두고, 그 소식을 공부 글에 넣는다.
# 크기(lv 2 큰 소식 / 0 작은 소식)는 news_size.py가 매김 (2026-12-30). 공부를 당기는 건 큰 소식뿐.
# 제목만 본 것이라 사실 확인은 공부(Claude, 출처 둘 이상)에서 한다. 지도에 바로 쓰지 않음.
import json, os, re, sys, time, datetime, urllib.request, urllib.parse, html
from email.utils import parsedate_to_datetime
import news_size
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'public', 'trend')
KST = datetime.timezone(datetime.timedelta(hours=9)); NOW = datetime.datetime.now(KST)
P = os.path.join(OUT, 'flows_news.json')
F = json.load(open(os.path.join(OUT, 'flows.json'), encoding='utf-8')); TK = F.get('tk') or {}
# 회사 → 물길·갈래
where = {}
for f in F['flows']:
    for b in f.get('br') or []:
        for c in b.get('cos') or []:
            if c in TK: where.setdefault(c, (f['id'], f['k'], b['n']))
    for c in f.get('big') or []:
        if c in TK: where.setdefault(c, (f['id'], f['k'], ''))
EN = re.compile(r"\b(acquir\w*|acquisition|takeover|buyout|merger|merg(e|es|ed|ing)|to buy|to sell|sells? .{0,30}(unit|business|stake)|spin-?off|"
                r"contract|award(ed|s)?|guidance|outlook|warn(s|ing)?|preannounc\w*|cuts? forecast|raises? forecast|strategic review|exclusive talks)\b", re.I)
KO = re.compile(r'인수|합병|M&A|매각|지분 ?(취득|매입)|수주|공급 ?계약|단일판매|공급 계약|가이던스|실적 (경고|쇼크)|어닝 ?(쇼크|서프라이즈)|증설|대규모 투자|분할')
BIG = re.compile(r'\$\s?\d+(\.\d+)?\s?(billion|bn|b)\b|\d+(\.\d+)?\s?(billion|bn)\b|\d+(\.\d+)?\s?조|\d{3,}억|역대 최대|사상 최대', re.I)
MA = re.compile(r'acquir|acquisition|takeover|buyout|merg|agree[sd]? to (buy|sell)|to be bought|인수|합병|M&A|매각|지분 ?(취득|매입)', re.I)
WARN = re.compile(r'warn|cuts? (its )?(forecast|guidance|outlook)|lowers? (its )?(forecast|guidance|outlook)|weak (revenue |sales )?outlook|profit warning|실적 경고|어닝 ?쇼크|하향', re.I)
NOISE = re.compile(r'stocks? to buy|to buy (now|before|yet)|is it (too late|cheap)|time to buy|should you buy|buy (it|this)|\d+ (stocks|reasons)', re.I)
def get(u):
    r = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(r, timeout=20).read().decode('utf-8', 'replace')
def items(x):
    for m in re.finditer(r'<item>(.*?)</item>', x, re.S):
        it = m.group(1); g = lambda t: (re.search(rf'<{t}>(.*?)</{t}>', it, re.S) or [None, ''])[1]
        t = html.unescape(re.sub(r'<!\[CDATA\[|\]\]>', '', g('title'))).strip(); u = html.unescape(re.sub(r'<!\[CDATA\[|\]\]>', '', g('link'))).strip()
        try: d = parsedate_to_datetime(g('pubDate')).astimezone(KST)
        except Exception: d = None
        src = html.unescape(g('source')) if '<source' in it else ''
        src = re.sub(r'<[^>]+>', '', src) or (re.search(r' - ([^-]+)$', t).group(1) if re.search(r' - ([^-]+)$', t) else '')
        yield t, u, d, src.strip()
got = []; since = NOW - datetime.timedelta(days=3); fails = 0
try: OLDJ = json.load(open(P, encoding='utf-8'))
except Exception: OLDJ = {}
ENN = dict(OLDJ.get('en') or {})   # 티커 → 영어 이름 첫 낱말 (한 번 찾으면 기억)
def en_name(s):
    if s in ENN: return ENN[s]
    try:
        m = json.loads(get(f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?range=1d&interval=1d'))['chart']['result'][0]['meta']
        w = re.sub(r'[,.]|\b(Inc|Corp|Corporation|Co|Company|Ltd|plc|Holdings?|Group|N\.?V|S\.?A)\b', ' ', m.get('shortName') or m.get('longName') or '').split()
        ENN[s] = w[0] if w and len(w[0]) >= 3 else (' '.join(w[:2]) if w else '')
    except Exception: ENN[s] = ''
    return ENN[s]
def keep(c, t, u, d, src, rx, need=None):
    if not d or d < since or NOISE.search(t) or not (rx.search(t) or news_size.GUIDE.search(t) or (news_size.RULE.search(t) and news_size.RULE_DO.search(t))): return
    if need and not any(re.search(rf'\b{re.escape(n)}\b', t, re.I) for n in need if n): return
    fid, fk, b = where.get(c, ('', '', ''))
    got.append(dict(d=d.strftime('%Y-%m-%d %H:%M'), s=TK[c]['s'], nm=c, f=fid, fk=fk, b=b, t=t[:160], u=u, src=src[:30], ma=bool(MA.search(t)), warn=bool(WARN.search(t)), big=bool(BIG.search(t))))
# 미국: 종목마다 야후 RSS
for c, v in TK.items():
    if v.get('m') != 'us': continue
    try:
        for t, u, d, src in items(get(f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={urllib.parse.quote(v['s'])}&region=US&lang=en-US")): keep(c, t, u, d, src or 'Yahoo', EN, need=[v['s'], en_name(v['s'])])
    except Exception as e: fails += 1; print('야후 실패', v['s'], repr(e)[:80])
    time.sleep(0.3)
# 한국: 구글 뉴스, 이름 6개씩 OR로 묶고 소식 말도 함께 (제목에 이름이 든 회사에 붙임)
kr = [(c, re.sub(r'\s+\d{6}(\.K[SQ])?$', '', c)) for c, v in TK.items() if v.get('m') == 'kr']
for i in range(0, len(kr), 6):
    grp = kr[i:i + 6]; q = '(' + ' OR '.join(f'"{n}"' for _, n in grp) + ') (인수 OR 합병 OR 수주 OR 공급계약 OR 매각 OR 가이던스) when:3d'
    try:
        for t, u, d, src in items(get('https://news.google.com/rss/search?' + urllib.parse.urlencode(dict(q=q, hl='ko', gl='KR', ceid='KR:ko')))):
            for c, n in grp:
                if news_size.about(t, [n], True): keep(c, t, u, d, src, KO)
    except Exception as e: fails += 1; print('구글 뉴스 실패', [n for _, n in grp], repr(e)[:80])
    time.sleep(1)
# 쌓기: 같은 제목(출처 꼬리 뺀 것)은 한 번, 14일만
OLD = OLDJ.get('items') or []
# 그 소식을 쓴 곳: 한국은 언론사 이름, 미국은 야후가 언론사를 안 알려 줘서 기사 주소. 2시간마다 다시 읽어도 한 번만 셈(전에는 다시 읽을 때마다 '더 쓴 곳'이 늘어 441까지 갔음)
who = lambda x: x.get('src') if re.search(r'\.K[SQ]$', x['s']) else (x.get('u') or '').split('?')[0]
def add(y, x):
    y['srcs'] = list(dict.fromkeys((y.get('srcs') or [who(y)]) + (x.get('srcs') or [who(x)])))[:12]; y['more'] = len(y['srcs']) - 1
norm = lambda t: re.sub(r'\s+-\s+[^-]+$', '', t).strip().lower()[:80]
seen = {}; allx = []
for x in sorted(OLD + got, key=lambda x: x['d']):
    k = (x['s'], norm(x['t']))
    if k in seen: add(seen[k], x); continue
    seen[k] = x; x.setdefault('srcs', [who(x)]); x['more'] = len(x['srcs']) - 1; allx.append(x)
# 같은 종목·같은 사건을 여러 언론사가 쓴 건 하나로 (해기 2026-12-09 "중복 정리해": 331건 중 73건이 이랬음)
# 첫 소식에서 3일 안, 제목 글자 두 개씩 묶음이 55% 넘게 겹치면 같은 사건. 남긴 소식의 more = 더 쓴 곳 수
def _g(t): t = re.sub(r'[^0-9a-z가-힣]', '', norm(t)); return {t[i:i + 2] for i in range(len(t) - 1)}
grp = {}; one = []
for x in allx:
    g = _g(x['t']); hit = None
    for y, gy, end in grp.get(x['s'], []):
        if x['d'][:10] <= end and g and gy and len(g & gy) / min(len(g), len(gy)) >= 0.55: hit = y; break
    if hit:
        add(hit, x); hit['ma'] = hit['ma'] or x['ma']; hit['warn'] = bool(hit.get('warn') or x.get('warn')); hit['big'] = hit['big'] or x['big']; continue
    end = (datetime.date.fromisoformat(x['d'][:10]) + datetime.timedelta(days=3)).isoformat()
    grp.setdefault(x['s'], []).append((x, g, end)); one.append(x)
allx = one
old = {(o['s'], norm(o['t'])): o.get('lv') for o in OLD}
names = lambda x: [re.sub(r'\s+\d{6}(\.K[SQ])?$', '', x['nm'])] if re.search(r'\.K[SQ]$', x['s']) else [x['s'], ENN.get(x['s'], '')]
news_size.grade(allx, names)
for x in allx:   # 며칠 뒤에야 여러 곳이 써서 커진 소식은 커진 날(bd)로 봐야 공부가 놓치지 않음
    if x['lv'] and not x.get('bd') and old.get((x['s'], norm(x['t']))) == 0: x['bd'] = NOW.strftime('%Y-%m-%d')
cnt = {}; allx2 = []
for x in allx:
    k = (x['s'], x['d'][:10], x['ma'], x.get('warn')); cnt[k] = cnt.get(k, 0) + (not x['lv'])
    if x['lv'] or cnt[k] <= 3: allx2.append(x)
allx = allx2
cut = (NOW - datetime.timedelta(days=14)).strftime('%Y-%m-%d')
allx = [x for x in allx if x['d'] >= cut]; far = {id(x) for x in allx[:-400]}; allx = [x for x in allx if x['lv'] or id(x) not in far]
new = len([x for x in allx if (x['s'], norm(x['t'])) not in {(o['s'], norm(o['t'])) for o in OLD}])
json.dump(dict(t=NOW.replace(microsecond=0).isoformat(), n=len(allx), new=new, fails=fails, en=ENN, items=allx), open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'flow_news: 새 소식 {new} · 모두 {len(allx)} · 큰 소식 {sum(1 for x in allx if x["lv"])} · 실패 {fails}')
for x in allx[-12:]: print(' ', x['d'], x['s'], (f"[큼 {x['kind']}]" if x['lv'] else f"[{x['lvw']}]"), x['t'][:90])
