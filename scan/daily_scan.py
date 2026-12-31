# 추세 감별사 매일 스캔: 미국 종목 전체에 미너비니 '필수 6개'를 돌려 public/trend/scan.json 을 만든다.
# 규칙 결과표일 뿐, 매매 추천이 아니다. GitHub Actions(scan.yml)가 평일 아침마다 실행한다.
import json, os, re, sys, time, datetime, warnings, urllib.request
import numpy as np, pandas as pd, yfinance as yf
_jd = json.dump
def _np(o):
    return o.item() if hasattr(o, 'item') else str(o)
json.dump = lambda *a, **k: _jd(*a, default=_np, **k)
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'public', 'trend', 'scan.json')
HIST = os.path.join(HERE, '..', 'public', 'trend', 'scan_hist.json')
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36', 'Accept': 'application/json, text/plain, */*', 'Accept-Language': 'en-US,en;q=0.9'}

def get(url, timeout=30):
    # 나스닥은 파이썬 기본 요청을 막아서 curl 로 받는다
    import subprocess
    r = subprocess.run(['curl', '-s', '-m', str(timeout), '-A', 'Mozilla/5.0', url], capture_output=True, text=True)
    return json.loads(r.stdout)

def num(x):
    try: return float(str(x).replace('$', '').replace(',', ''))
    except Exception: return 0.0

# 1) 종목 목록: 나스닥 전체 목록 → 시총 3억$·주가 $10 이상. 실패하면 지난 목록을 쓴다.
UFILE = os.path.join(HERE, 'universe.txt')
IFILE = os.path.join(HERE, 'universe_ind.json')   # 종목 → 업종. 나스닥 목록을 못 받는 날 업종 순위·모델이 이걸로 돈다
try:
    # 나스닥 목록 서버가 가끔 응답을 안 줌(12/18 아침: 목록이 비어 업종 순위·모델이 멈추고 신호가 12/16 종가에 머묾) → 세 번까지 다시 받음
    for _t in range(3):
        try: rows = get('https://api.nasdaq.com/api/screener/stocks?tableonly=true&download=true', 60)['data']['rows']; break
        except Exception as e:
            if _t == 2: raise
            print('universe retry', e); time.sleep(20)
    U = sorted({r['symbol'].strip() for r in rows if num(r['marketCap']) >= 3e8 and num(r['lastsale']) >= 10
                and re.fullmatch(r'[A-Z]{1,5}', r['symbol'].strip())})
    if len(U) > 1000:
        open(UFILE, 'w').write(' '.join(U))
        json.dump({r['symbol'].strip(): (r.get('industry') or '').strip() for r in rows if (r.get('industry') or '').strip()},
                  open(IFILE, 'w'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    RAWU = json.dumps({'data': {'rows': rows}})
except Exception as e:
    print('universe fetch failed:', e)
    U = open(UFILE).read().split()
    try: rows = [dict(symbol=k, industry=v) for k, v in json.load(open(IFILE)).items()]
    except Exception as e2: print('saved industries failed:', e2); rows = []
    RAWU = json.dumps({'data': {'rows': rows}}); print('지난 목록·업종으로 계속', len(U), len(rows))
print('universe', len(U))

# 2) 가격 3년치 (모델이 3년치로 15년 백테스트와 같은 판단을 냄) (나눠서 받기)
SPL = {}   # 주식 분할 {종목: [(분할일, 몇 배)…]} — 분할 전 주당 이익을 지금 주식 수로 맞추는 데 씀(sec_q.split_k)
def dl(tickers):
    for k in range(3):
        try: raw = yf.download(tickers, period='3y', interval='1d', auto_adjust=True, actions=True, group_by='ticker', threads=True, progress=False); break
        except Exception as e: print('download retry', e); time.sleep(5)
    else: return None
    kd = lambda c: c[-1] if isinstance(c, tuple) else c
    for c in raw.columns:
        if kd(c) == 'Stock Splits' and isinstance(c, tuple):
            z = raw[c]; z = [(str(t)[:10], float(r)) for t, r in z[z > 0].items()]
            if z: SPL[c[0]] = z
    return raw.loc[:, [kd(c) not in ('Dividends', 'Stock Splits', 'Capital Gains') for c in raw.columns]]   # 가격 칸만 (전과 같은 모양)
frames = {}; young = {}   # young: 상장 1년 안 된 새내기주(주가 30~259일). 모델 행렬에는 안 넣고 추천 목록의 새내기주 유형에만 씀
for i in range(0, len(U), 300):
    part = U[i:i + 300]; raw = dl(part)
    if raw is None: continue
    for s in part:
        try:
            d = raw[s].dropna()
            if len(d) >= 260: frames[s] = d
            elif len(d) >= 30: young[s] = d   # 30거래일(약 6주): 미너비니의 2021 공개 매수 중 TSP 37일·IPSC 약 40일·ZIM 48일째가 있음
        except Exception: pass
print('young', len(young))
spy = dl(['SPY'])
spy = spy['SPY'].dropna() if isinstance(spy.columns, pd.MultiIndex) else spy.dropna()
print('priced', len(frames))
# 야후가 최근 하루를 빈칸으로 줄 때가 있음(12/16 저녁: 12/15 일봉 값이 빈칸 → 12/14 종가로 되돌아감). 이미 돈 날보다 앞선 종가면 파일을 그대로 둠
try: _last = max(h.get('asof', '') for h in json.load(open(HIST)))
except Exception: _last = ''
if _last and str(spy.index[-1].date()) < _last:
    print('야후 종가가 %s까지만 옴 · 이미 %s까지 돌았음 → 파일을 그대로 둠' % (spy.index[-1].date(), _last)); sys.exit(0)
# 종목마다도 같은 빈칸이 올 수 있음(묶음 하나만 빈칸이면 그 종목들은 조용히 어제 종가로 판단됨) → 최근 하루가 빈 종목을 세고, 많으면 두 번까지 다시 받음
_stale = lambda: [s for s in frames if frames[s].index[-1] < spy.index[-1]]
STALE = _stale()
for _k in range(2):
    if len(STALE) <= max(20, 0.02 * len(frames)): break
    print('최근 하루가 빈 종목', len(STALE), '개 → 다시 받음'); time.sleep(90)
    for i in range(0, len(STALE), 300):
        part = STALE[i:i + 300]; raw = dl(part)
        if raw is None: continue
        for s in part:
            try:
                d = raw[s].dropna()
                if len(d) >= 260 and d.index[-1] > frames[s].index[-1]: frames[s] = d
            except Exception: pass
    STALE = _stale()
print('stale', len(STALE), '/', len(frames))
if len(STALE) > 0.05 * len(frames):   # 12/18 낮: 961/2728이 빈 채로 돌아 아침 신호 4개를 0개로 덮어씀 → 이럴 땐 아무것도 안 쓰고 멈춤(앞선 파일 지킴)
    print('최근 하루가 빈 종목이 5%를 넘어 멈춤 · 앞선 파일을 그대로 둠'); sys.exit(3)

def rs(c):
    r = lambda k: c[-1] / c[max(0, len(c) - 1 - k)] - 1
    return 0.4 * r(63) + 0.2 * r(126) + 0.2 * r(189) + 0.2 * r(252)
SRS = rs(spy['Close'].values)

def zig(H, Lw, s, e, th=0.05):
    pts = []; mode = None; ei = s; ep = H[s]
    for i in range(s + 1, e + 1):
        if mode != 'down':
            if H[i] >= ep: ep, ei = H[i], i
            elif Lw[i] <= ep * (1 - th): pts.append(('P', ei, ep)); mode = 'down'; ep, ei = Lw[i], i
        else:
            if Lw[i] <= ep: ep, ei = Lw[i], i
            elif H[i] >= ep * (1 + th): pts.append(('T', ei, ep)); mode = 'up'; ep, ei = H[i], i
    if mode == 'down': pts.append(('T', ei, ep))
    return pts

# 상대강도 순위(RS 1~99): 전체 종목 안에서 가중 수익률 순위 (책: 70 이상)
RSS = {}
for s_, d_ in frames.items():
    try: RSS[s_] = rs(d_['Close'].values)
    except Exception: pass
_ord = sorted(RSS, key=lambda k: RSS[k]); RSR = {k: int(round(i / max(1, len(_ord) - 1) * 98 + 1)) for i, k in enumerate(_ord)}
# 3) 필수 1~5 (차트) — 관심 탭 watchCheck 와 같은 규칙
res = []
BR = dict(n=0, a50=0, a200=0, t7=0, nh=0, nl=0)
for s, d in frames.items():
    try:
        H, Lw, C, V = d['High'].values, d['Low'].values, d['Close'].values, d['Volume'].values
        L = len(C) - 1; c = C[L]; cs = pd.Series(C)
        m50, m150, m200 = [cs.rolling(n).mean().values for n in (50, 150, 200)]
        tp = [c > m150[L] and c > m200[L], m150[L] > m200[L], m200[L] > m200[L - 22], m50[L] > m150[L] and m50[L] > m200[L],
              c > m50[L], c >= 1.3 * Lw[L - 251:].min(), c >= 0.75 * H[L - 251:].max()]
        n = int(sum(map(bool, tp)))
        BR['n'] += 1; BR['a50'] += int(c > m50[L]); BR['a200'] += int(c > m200[L]); BR['t7'] += int(n == 7)
        BR['nh'] += int(H[L] >= H[L - 251:L].max()); BR['nl'] += int(Lw[L] <= Lw[L - 251:L].min())
        if n < 7: continue
        rsd = rs(C) - SRS; rsr = RSR.get(s, 0)
        a0 = max(0, L - 250)
        for i in range(a0, L - 2):
            if H[i] > H[a0]: a0 = i
        cons = []; lp = None
        for t, i, p in zig(H, Lw, a0, L):
            if t == 'P': lp = (i, p)
            elif lp: cons.append((lp[0], i, 1 - p / lp[1])); lp = None
        cons = cons[-6:]
        if not cons: continue
        last = cons[-1]; pivot = H[last[0]]; dist = c / pivot - 1
        av = lambda i: V[max(0, i - 50):i].mean()
        cross = -1
        for i in range(L, max(a0, L - 25), -1):
            if C[i] > pivot and C[i - 1] <= pivot: cross = i; break
        since = None if cross < 0 else L - cross; bvr = 0.0 if cross < 0 else float(V[cross] / av(cross))
        stop = Lw[last[1]]; risk = 1 - stop / max(c, pivot)
        m = [rsr >= 70, dist >= 0, since is not None and bvr >= 1.4, 0 <= dist <= 0.05, risk <= 0.10]
        if sum(m) < 4: continue
        res.append(dict(s=s, ok=int(sum(m)), m=[bool(x) for x in m], rsd=round(float(rsd), 3), rsr=rsr, dist=round(float(dist), 3), since=since, bvr=round(bvr, 2),
                        risk=round(float(risk), 3), pivot=round(float(pivot), 2), stop=round(float(stop), 2), cons=[round(float(x[2]), 3) for x in cons],
                        price=round(float(c), 2), asof=str(d.index[-1].date())))
    except Exception as e:
        pass
print('candidates', len(res))

def fund_info(s):
    t = yf.Ticker(s)
    ed = t.get_earnings_dates(limit=16).sort_index(); past = ed[ed['Reported EPS'].notna()]
    e = list(past['Reported EPS'].values.astype(float))
    yoy = [None if e[k - 4] <= 0 or np.isnan(e[k - 4]) or np.isnan(e[k]) else round(e[k] / e[k - 4] - 1, 3) for k in range(max(4, len(e) - 4), len(e))]
    row = lambda df, n: [float(x) for x in df.loc[n].values] if n in df.index else []
    q = t.quarterly_income_stmt; rev = row(q, 'Total Revenue'); op = row(q, 'Operating Income')
    ry = [round(rev[i] / rev[i + 4] - 1, 3) for i in range(len(rev) - 4) if rev[i + 4] and not np.isnan(rev[i]) and not np.isnan(rev[i + 4])][::-1]
    qm = [round(o / r, 3) for r, o in zip(rev[:4], op[:4]) if r and not np.isnan(r) and not np.isnan(o)][::-1]
    a = t.income_stmt; ar = row(a, 'Total Revenue'); ao = row(a, 'Operating Income')
    am = [round(o / r, 3) for r, o in zip(ar, ao) if r and not np.isnan(r) and not np.isnan(o)][:4][::-1]
    ag = [round(ar[i] / ar[i + 1] - 1, 3) for i in range(min(3, len(ar) - 1)) if ar[i + 1] and not np.isnan(ar[i]) and not np.isnan(ar[i + 1])][::-1]
    info = t.info or {}
    return dict(eps=yoy, rev=ry, qm=qm, am=am, ag=ag, ind=info.get('industry', ''), sec=info.get('sector', ''))

# 4) 필수 6 (실적 발표일) + 필수 7 (이익·매출 증가) 은 후보만 확인
# 나스닥은 지난 발표일을 '11/4/2026'처럼 한 자리로도 줌 → 한두 자리 모두 읽음 (12/19: 두 자리만 읽어 매그나이트가 '실적 발표일 확인 필요'로 신호에서 빠졌음)
def earn_date(s):
    try:
        t = get(f'https://api.nasdaq.com/api/analyst/{s}/earnings-date')['data']['reportText'] or ''
        m = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', t)
        if m: return datetime.date(int(m[3]), int(m[1]), int(m[2])).isoformat(), False
        row = get(f'https://api.nasdaq.com/api/company/{s}/earnings-surprise')['data']['earningsSurpriseTable']['rows'][0]
        m = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', row['dateReported'])
        if m: return (datetime.date(int(m[3]), int(m[1]), int(m[2])) + datetime.timedelta(days=91)).isoformat(), True
    except Exception: pass
    return None, False

def eps_note(s):
    try:
        ed = yf.Ticker(s).get_earnings_dates(limit=12).sort_index(); p = ed[ed['Reported EPS'].notna()]
        e = list(p['Reported EPS'].astype(float))
        y = [None if e[k - 4] <= 0 else round(e[k] / e[k - 4] - 1, 2) for k in range(max(4, len(e) - 4), len(e))]
        txt = ' → '.join('적자기준' if v is None else f'{v * 100:+.0f}%' for v in y)
        acc = len(y) >= 2 and y[-1] is not None and y[-1] >= 0.25 and (y[-2] is None or y[-1] > y[-2])
        return txt, acc
    except Exception: return '', False

res.sort(key=lambda x: (-x['ok'], x['risk']))
names = ['템플릿·RS 70↑', '피벗 돌파', '돌파 거래량', '피벗 5% 안', '손절 10% 안']
today = datetime.date.fromisoformat(res[0]['asof']) if res else datetime.date.today()
P, N = [], []
FI = {}
for x in res[:60]:
    ed, est = earn_date(x['s'])
    soon = ed is not None and 0 <= (datetime.date.fromisoformat(ed) - today).days <= 14
    try: FI[x['s']] = f = fund_info(x['s']); f['rs'] = x['rsr']
    except Exception: f = None
    ys = [v for v in (f or {}).get('eps', []) if v is not None]; e7 = ys[-1] if ys else None
    rv = (f or {}).get('rev', []); r7 = rv[-1] if rv else None
    fund_ok = e7 is not None and r7 is not None and e7 >= 0.2 and r7 >= 0.1
    acc = len(ys) >= 2 and ys[-1] >= 0.25 and ys[-1] > ys[-2]
    eps = ' → '.join('적자기준' if v is None else f'{v * 100:+.0f}%' for v in (f or {}).get('eps', []))
    miss = [n for n, v in zip(names, x['m']) if not v] + (['실적 발표 코앞'] if soon else []) + (['실적 발표일 확인 필요'] if ed is None else []) \
        + ([] if fund_ok else ['실적(EPS +20%·매출 +10%)'])
    why = (f"[{today.strftime('%m/%d')} 스캔] " + ('필수 7개 통과' if not miss else '빠진 것: ' + ', '.join(miss)) +
           f". RS {x['rsr']}, 피벗 ${x['pivot']}, 손절 {x['risk'] * 100:.1f}%" + (f", 거래량 {x['bvr']}배" if x['since'] is not None else '') +
           (f". EPS {eps}" + (' (가속)' if acc else '') if eps else '') + (f", 매출 {r7 * 100:+.0f}%" if r7 is not None else ''))
    item = dict(s=x['s'], why=why, acc=bool(acc), earn=ed, earnEst=bool(est), fund=bool(fund_ok))
    if not miss: P.append(item)
    elif len(miss) == 1 and len(N) < 12: N.append(item)
    time.sleep(0.3)

out = dict(asof=today.isoformat(), n=len(frames), stale=len(STALE), pass_=P, near=N, made=datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC'))
out['pass'] = out.pop('pass_')
json.dump(out, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
try: hist = json.load(open(HIST))
except Exception: hist = []
hist = [h for h in hist if h.get('asof') != out['asof']] + [dict(asof=out['asof'], n=out['n'], pass_list=[p['s'] for p in P], near=[p['s'] for p in N])]
json.dump(hist[-120:], open(HIST, 'w'), ensure_ascii=False, separators=(',', ':'))
print('pass', [p['s'] for p in P], 'near', [p['s'] for p in N])

# 5) 시장 현황판 (trend/mkt.json): 지수·VIX·금리·업종 날씨·시장 체력·스캔 추이
MK = os.path.join(HERE, '..', 'public', 'trend', 'mkt.json')
SECT = {'XLK': '기술', 'SMH': '반도체', 'IGV': '소프트웨어', 'XLC': '통신·미디어', 'XLY': '경기소비재', 'XLP': '필수소비재', 'XLV': '헬스케어',
        'XLF': '금융', 'XLI': '산업재', 'XLE': '에너지', 'XLB': '소재', 'XLRE': '부동산', 'XLU': '유틸리티'}
IDX = {'SPY': 'S&P500', 'QQQ': '나스닥100', 'IWM': '중소형주(러셀2000)'}
raw = dl(list(SECT) + list(IDX) + ['^VIX', '^TNX'])
def ser(t):
    try: return raw[t]['Close'].dropna()
    except Exception: return None
def trend(c):
    v = c.values; L = len(v) - 1; m50 = c.rolling(50).mean().values; m200 = c.rolling(200).mean().values
    return dict(last=round(float(v[L]), 2), r20=round(float(v[L] / v[L - 20] - 1), 4), r63=round(float(v[L] / v[L - 63] - 1), 4),
                a50=bool(v[L] > m50[L]), a200=bool(v[L] > m200[L]), up50=bool(m50[L] > m50[L - 10]))
def ddays(t):
    try:
        d = raw[t].dropna(); C, V = d['Close'].values, d['Volume'].values
        return int(sum(1 for i in range(len(C) - 25, len(C)) if C[i] < C[i - 1] * 0.998 and V[i] > V[i - 1]))
    except Exception: return None
idx = {}
for t, nm in IDX.items():
    c = ser(t)
    if c is not None: idx[t] = dict(name=nm, dd=ddays(t), **trend(c))
sect = []
for t, nm in SECT.items():
    c = ser(t)
    if c is not None: sect.append(dict(t=t, name=nm, **trend(c)))
sect.sort(key=lambda x: -(x['r20'] + x['r63']))
vix = ser('^VIX'); tnx = ser('^TNX')
mk = dict(asof=out['asof'], made=out['made'], idx=idx, sect=sect,
          vix=None if vix is None else dict(last=round(float(vix.iloc[-1]), 2), chg20=round(float(vix.iloc[-1] - vix.iloc[-21]), 2)),
          tnx=None if tnx is None else dict(last=round(float(tnx.iloc[-1]), 2), chg20=round(float(tnx.iloc[-1] - tnx.iloc[-21]), 2)),
          breadth=dict(n=BR['n'], a50=round(BR['a50'] / max(1, BR['n']), 3), a200=round(BR['a200'] / max(1, BR['n']), 3),
                       t7=BR['t7'], nh=BR['nh'], nl=BR['nl']),
          scan=[dict(asof=h['asof'], p=len(h.get('pass_list', [])), n=len(h.get('near', []))) for h in hist[-10:]])
try: prev = json.load(open(MK)).get('bh', [])
except Exception: prev = []
today_b = dict(asof=mk['asof'], a50=mk['breadth']['a50'], a200=mk['breadth']['a200'], t7=mk['breadth']['t7'], nh=mk['breadth']['nh'], nl=mk['breadth']['nl'],
               vix=(mk['vix'] or {}).get('last'), tnx=(mk['tnx'] or {}).get('last'))
mk['bh'] = ([b for b in prev if b.get('asof') != mk['asof']] + [today_b])[-60:]
json.dump(mk, open(MK, 'w'), ensure_ascii=False, separators=(',', ':'))
print('market', mk['breadth'], [x['name'] for x in sect[:3]])

# 5-1) 밥그릇 자료(surge.json)는 12/31부터 안 만듦. surge 모듈은 아래 한글 이름(ko_names)에만 씀
try:
    sys.path.insert(0, HERE); import surge
except Exception as e: print('surge import failed', e)

# 6) 스캔 종목 실적 자료를 fund2.json 에 채워 넣기 (관심 탭 가산점: 실적 가속·매출·이익률)
FP = os.path.join(HERE, '..', 'public', 'trend', 'fund2.json')
try: F2 = json.load(open(FP))
except Exception: F2 = dict(asof='', d={})
for k, v in FI.items(): F2['d'][k] = v
F2['rs'] = {k: v for k, v in RSR.items() if v >= 50}
F2['asof'] = out['asof']
clean = lambda x: None if isinstance(x, float) and (np.isnan(x) or np.isinf(x)) else [clean(v) for v in x] if isinstance(x, list) else {k: clean(v) for k, v in x.items()} if isinstance(x, dict) else x
json.dump(clean(F2), open(FP, 'w'), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
print('fund2', len(F2['d']))

# 6-2) 업종 순위 (trend/ind.json): 미너비니 "주도 업종의 1~2등"
try:
    from collections import defaultdict
    INDM = {r['symbol'].strip(): (r.get('industry') or '').strip() for r in rows}
    G = defaultdict(list)
    for k_, v_ in RSR.items():
        if INDM.get(k_): G[INDM[k_]].append((v_, k_))
    grp = sorted([(i, float(np.median([v for v, _ in L])), len(L)) for i, L in G.items() if len(L) >= 3], key=lambda x: -x[1])
    rank = {g[0]: n + 1 for n, g in enumerate(grp)}
    SI = {}
    for i, L in G.items():
        if i not in rank: continue
        L.sort(reverse=True)
        for n, (v, k_) in enumerate(L): SI[k_] = [i, rank[i], len(grp), n + 1, len(L)]
    json.dump(dict(asof=out['asof'], groups=[[i, round(m), n] for i, m, n in grp], s=SI),
              open(os.path.join(HERE, '..', 'public', 'trend', 'ind.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print('industries', len(grp))
except Exception as e:
    print('industry rank failed:', e)

# 6-3) 오늘의 A등급 (trend/agrade.json): 검증한 매수 조건 + A등급(RS 90+VCP 또는 주도 업종 상위 20% 안 1~2등)
#      brk = 오늘 돌파(사는 자리), near = 피벗까지 3% 안(미리 관심에)
try:
    try: SI
    except NameError: SI = {}
    gn = max([v[2] for v in SI.values()] or [1])
    def prin(d_, H, Lw, C, V, L, rr, pp=False):
        # 숙련도 검증을 통과한 미너비니 원칙 중 이 자리에 맞는 것
        out = ['파워 플레이'] if pp else []
        if rr >= 95: out.append('RS 95')
        try:
            m200 = pd.Series(C).rolling(200).mean().values; v5 = pd.Series(V).rolling(50).mean().values
            hp = pd.Series(H).rolling(30).max().shift(1).values; nb = 0
            for k in range(max(1, L - 500), L + 1):
                if not C[k] > m200[k]: nb = 0
                elif C[k] > hp[k] and C[k - 1] <= hp[k - 1] and V[k] >= 1.4 * v5[k - 1]: nb += 1
            if nb <= 2: out.append('첫 박스(%d번째)' % max(1, nb))
        except Exception: pass
        v50 = V[L - 50:L].mean()
        r5 = H[L - 5:L].max() / Lw[L - 5:L].min() - 1; r10 = H[L - 10:L].max() / Lw[L - 10:L].min() - 1
        dep = 1 - Lw[L - 59:L + 1].min() / H[L - 59:L + 1].max()
        if r5 <= 0.05 and r10 <= 0.10 and dep <= 0.35 and V[L - 10:L].min() <= 0.6 * v50: out.append('좁은 VCP')
        try:
            w = d_['Close'].resample('W-FRI').last().dropna().values[-4:-1]
            if len(w) == 3 and w.max() / w.min() - 1 <= 0.015 and rr >= 97 and C[L] >= 0.9 * H[L - 251:].max(): out.append('대장주 3주 타이트')
        except Exception: pass
        return out
    AB, AN = [], []
    for s_, d_ in frames.items():
        try:
            H, Lw, C, V = d_['High'].values, d_['Low'].values, d_['Close'].values, d_['Volume'].values
            L = len(C) - 1; c = C[L]; cs = pd.Series(C)
            m50, m150, m200 = [cs.rolling(n).mean().values for n in (50, 150, 200)]
            if not (c > m150[L] and c > m200[L] and m150[L] > m200[L] and m200[L] > m200[L - 21] and m50[L] > m150[L] and m50[L] > m200[L]
                    and c > m50[L] and c >= 1.3 * Lw[L - 251:].min() and c >= 0.75 * H[L - 251:].max()): continue
            rr = RSR.get(s_, 0)
            if rr < 70: continue
            v50 = V[L - 50:L].mean(); piv = H[L - 30:L].max()
            depth = 1 - Lw[L - 59:L + 1].min() / H[L - 59:L + 1].max()
            tight = 1 - Lw[L - 10:L].min() / H[L - 10:L].max()
            if depth > 0.35 or tight > 0.12: continue
            rg = lambda a, b: H[L - b:L - a].max() / Lw[L - b:L - a].min() - 1
            r1, r2, r3 = rg(40, 60), rg(20, 40), rg(1, 20)
            vcp = r3 < r2 < r1 and r3 <= 0.15
            si = SI.get(s_); top = bool(si and si[1] <= max(1, round(si[2] * 0.2))); lead = bool(si and si[3] <= 2)
            if not (rr >= 90 and vcp): continue   # 15년 검증: 업종 1~2등은 A가 아니라 B
            stop = max(Lw[L - 9:L + 1].min() * 0.99, c * 0.92)
            pr = prin(d_, H, Lw, C, V, L, rr)
            fi = FI.get(s_) or {}; ey = [v for v in fi.get('eps', []) if v is not None]; ry = fi.get('rev', [])
            if len(ey) >= 2 and ey[-1] >= 0.25 and ey[-1] > ey[-2] and ry and ry[-1] >= 0.2: pr.append('실적 가속')
            if not pr: continue   # 15년 검증: 검증된 원칙이 하나도 안 겹치는 돌파는 안 삼
            row = dict(s=s_, rs=int(rr), px=round(float(c), 2), piv=round(float(piv), 2), stop=round(float(stop), 2),
                       why='RS ' + str(int(rr)) + ' + VCP · ' + ', '.join(pr), pr=pr, ind=si[0] if si else '')
            if c > piv and C[L - 1] <= piv and V[L] >= 1.4 * v50 and c <= piv * 1.05:
                row['vol'] = round(float(V[L] / v50), 2); AB.append(row)
            elif piv * 0.97 <= c <= piv:
                row['dist'] = round(float(c / piv - 1), 3); AN.append(row)
        except Exception:
            pass
    AB.sort(key=lambda x: -x['rs']); AN.sort(key=lambda x: x['dist'], reverse=True)
    # 파워 플레이 (15년 검증: 좋은 장에 위험 3.5%·한 종목 최대 50%로 몰면 연 20%대)
    PB, PN = [], []
    for s_, d_ in frames.items():
        try:
            H, Lw, C, V = d_['High'].values, d_['Low'].values, d_['Close'].values, d_['Volume'].values
            L = len(C) - 1; c = C[L]
            if H[L - 55:L - 15].max() / Lw[L - 75:L - 15].min() < 1.9: continue
            fh = H[L - 15:L].max(); fl = Lw[L - 15:L].min()
            if 1 - fl / fh > 0.25 or c <= pd.Series(C).rolling(50).mean().values[L]: continue
            v50 = V[L - 50:L].mean(); stop = max(fl * 0.99, c * 0.92)
            pr = prin(d_, H, Lw, C, V, L, RSR.get(s_, 0), True)
            row = dict(s=s_, rs=int(RSR.get(s_, 0)), px=round(float(c), 2), piv=round(float(fh), 2), stop=round(float(stop), 2), why=', '.join(pr), pr=pr, ind='')
            if c > fh and C[L - 1] <= fh and V[L] >= 1.4 * v50: row['vol'] = round(float(V[L] / v50), 2); PB.append(row)
            elif fh * 0.97 <= c <= fh: row['dist'] = round(float(c / fh - 1), 3); PN.append(row)
        except Exception:
            pass
    # 대장주 돌파 수 (10일 합) — 15년 검증: 지수가 애매해도 이게 많으면 '좋은 장'
    BRD = None
    try:
        CC = pd.DataFrame({k: v['Close'] for k, v in frames.items()}); HH = pd.DataFrame({k: v['High'] for k, v in frames.items()})
        LL = pd.DataFrame({k: v['Low'] for k, v in frames.items()}); VV = pd.DataFrame({k: v['Volume'] for k, v in frames.items()})
        r_ = 0.4*CC.pct_change(63)+0.2*CC.pct_change(126)+0.2*CC.pct_change(189)+0.2*CC.pct_change(252); RR = r_.rank(axis=1, pct=True)*100
        a50, a150, a200 = CC.rolling(50).mean(), CC.rolling(150).mean(), CC.rolling(200).mean()
        tt_ = (CC>a150)&(CC>a200)&(a150>a200)&(a200>a200.shift(21))&(a50>a150)&(a50>a200)&(CC>a50)&(CC>=LL.rolling(252).min()*1.3)&(CC>=HH.rolling(252).max()*0.75)
        pv = HH.rolling(30).max().shift(1); v5 = VV.rolling(50).mean()
        bk = (CC>pv)&(CC.shift(1)<=pv.shift(1))&(VV>=1.4*v5)&(CC<=pv*1.05)
        dp = 1-LL.rolling(60).min()/HH.rolling(60).max(); tg = 1-LL.rolling(10).min().shift(1)/HH.rolling(10).max().shift(1)
        n10 = (tt_&bk&(RR>=70)&(dp<=0.35)&(tg<=0.12)).sum(axis=1).rolling(10).sum().dropna()
        n10 = n10.iloc[252:] if len(n10) > 300 else n10
        BRD = dict(n=int(n10.iloc[-1]), q60=float(n10.quantile(0.6)), q20=float(n10.quantile(0.2)))
        BRD['good'] = BRD['n'] >= BRD['q60']; BRD['bad'] = BRD['n'] <= BRD['q20']
        sg = (tt_&bk&(RR>=70)&(dp<=0.35)&(tg<=0.12)).iloc[-21:-1]; last = CC.iloc[-1]; tot = fl = 0
        for dt, r in sg.iterrows():
            for j in r.index[r.values]:
                if pd.notna(last[j]) and pd.notna(CC.at[dt, j]): tot += 1; fl += last[j] < CC.at[dt, j] * 0.95
        sc0 = spy['Close'].values; near = sc0[-1] >= sc0[-252:].max() * 0.95
        BRD['fail_n'], BRD['fail_r'] = tot, round(fl / tot, 2) if tot else 0
        BRD['fail'] = bool(tot >= 10 and fl / tot >= 0.6 and near)
    except Exception as e:
        print('breadth failed:', e)

    # 팔로스루 데이 (미너비니·오닐): S&P가 고점에서 10%↑ 빠진 뒤, 반등 4일째부터 +1.25%↑ & 거래량 전날보다 많은 날
    #  → 반등 저점을 깨거나 고점 2% 안으로 돌아올 때까지 '좋은 장'으로 본다
    try:
        sc_, sv_ = spy['Close'].values, spy['Volume'].values; hi_ = np.maximum.accumulate(sc_)
        st_, low_, lk_, fl_, fd_ = 'none', None, None, None, None
        for k_ in range(1, len(sc_)):
            c_ = sc_[k_]
            if st_ == 'none' and c_ < hi_[k_] * 0.9: st_, low_, lk_ = 'down', c_, k_
            if st_ == 'down':
                if c_ < low_: low_, lk_ = c_, k_
                elif k_ - lk_ >= 3 and c_ >= sc_[k_ - 1] * 1.0125 and sv_[k_] > sv_[k_ - 1]: st_, fl_, fd_ = 'ftd', low_, str(spy.index[k_].date())
            if st_ == 'ftd':
                if c_ < fl_: st_, low_, lk_ = 'down', c_, k_
                if c_ >= hi_[k_] * 0.98: st_ = 'none'
        if BRD is not None: BRD['ftd'] = st_ == 'ftd'; BRD['ftd_d'] = fd_ if st_ == 'ftd' else None; BRD['dn'] = st_ == 'down'
    except Exception as e:
        print('ftd failed:', e)
    try: _AGP = open(os.path.join(HERE, '..', 'public', 'trend', 'agrade.json')).read()   # 모델이 실패하면 어제 모델 결과를 그대로 둠
    except Exception: _AGP = ''
    json.dump(dict(asof=out['asof'], brk=AB[:20], near=AN[:30], ppb=PB[:15], ppn=PN[:15], brd=BRD), open(os.path.join(HERE, '..', 'public', 'trend', 'agrade.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print('A-grade', len(AB), len(AN))
except Exception as e:
    print('A-grade failed:', e)

# 6-4) 모델 그대로 (15년 백테스트 연 23% 엔진 = scan/model_bt.py). 오늘의 A등급·시장 판단·관심 기준을 모델이 낸다
try:
    import model_today, sec_q
    t0 = time.time(); SQ = sec_q.fetch(list(frames) + list(young), SPL); print('sec', len(SQ), '분할', len(SPL), '%.0fs' % (time.time() - t0))
    MO, MG = model_today.run(frames, spy, RAWU, SQ)
    k_ = MG['NI'] - 1; cols_ = MG['cols']; last_ = lambda X: (X.values if hasattr(X, 'values') else X)[k_]
    v_ = last_(MG['V']) / last_(MG['v50']); C_ = last_(MG['C']); PV_ = last_(MG['piv']); RS_ = np.nan_to_num(last_(MG['RSR']))
    # 가격이 묶인 종목(인수 확정 등): 돌파 전 60일 동안 고가÷저가-1 이 4% 미만 → 목록에서 뺌 (exp46: 수익에 영향 없음)
    # 갭 돌파: 시가가 전날 종가보다 5%↑ 뛰었으면 앱에서 '뉴스 확인' 표시 (exp44: 갭 돌파를 빼면 수익이 크게 줄어 빼지는 않음)
    try:
        H_ = MG['H'].values; L_ = MG['Lo'].values; O_ = MG['O'].values; Cv_ = MG['C'].values
        with np.errstate(all='ignore'): rng60_ = np.nanmax(H_[k_-60:k_], axis=0)/np.nanmin(L_[k_-60:k_], axis=0)-1; gap_ = O_[k_]/Cv_[k_-1]-1; far_ = Cv_[k_-1]/PV_-1
        rng60_ = np.nan_to_num(rng60_, nan=1.0); gap_ = np.nan_to_num(gap_); far_ = np.nan_to_num(far_)
    except Exception as e:
        print('peg/gap failed:', e); rng60_ = np.ones(len(cols_)); gap_ = np.zeros(len(cols_)); far_ = np.zeros(len(cols_))
    peg_ = lambda j: rng60_[j] < 0.04
    # SEPA 실적: 최근 분기 EPS·매출이 전년 같은 분기보다 얼마나 늘었나 (SEC 공시). f = 'A' EPS +25%↑·매출 +20%↑ / 'B' EPS +25%↑ / 'C' 그 밖 / 'N' 자료 없음
    try: EG_ = MG['EG'][k_]; RG_ = MG['RG'][k_]
    except Exception as e: print('fund failed:', e); EG_ = np.full(len(cols_), np.nan); RG_ = np.full(len(cols_), np.nan)
    # SEPA 회사 목록(회사 → 차트, 연구실 exp52): 1년 평균 매출 성장 +15%↑ · 최근 분기 매출 +10%↑ · 최근 분기 EPS 안 줄음. 이 목록에 든 회사만 사는 자리
    try:
        _RGh = np.asarray(MG['RG'])[max(0, k_-251):k_+1]; _ok = np.isfinite(_RGh).sum(0) >= 120
        with np.errstate(all='ignore'): RG4_ = np.where(_ok, np.nanmean(_RGh, axis=0), np.nan)
        CO_ = (np.nan_to_num(RG4_, nan=-9) >= 0.15) & (np.nan_to_num(RG_, nan=-9) >= 0.10) & (np.nan_to_num(EG_, nan=-9) >= 0)
    except Exception as e: print('co failed:', e); RG4_ = np.full(len(cols_), np.nan); CO_ = np.ones(len(cols_), bool)
    print('SEPA 회사 목록', int(CO_.sum()), '개')
    def fund_(j):
        e, r = EG_[j], RG_[j]; eo = None if e != e else int(round(max(-9.99, min(9.99, float(e)))*100)); ro = None if r != r else int(round(max(-9.99, min(9.99, float(r)))*100))
        return eo, ro, ('N' if eo is None else 'A' if (eo >= 25 and ro is not None and ro >= 20) else 'B' if eo >= 25 else 'C')
    def rw(j, kind, x=None):
        x = x or {}; pr = x.get('pr', [])
        return dict(s=cols_[j], g=x.get('grade', 'A' if RS_[j] >= 90 and bool(last_(MG['vcp'])[j]) else 'B'), rs=int(RS_[j]), px=round(float(C_[j]), 2),
                    piv=round(float(PV_[j]), 2), stop=x.get('stop', round(float(np.nanmin(MG['LV'][k_-9:k_+1, j]) * 0.99), 2)), sure=x.get('sure', False),
                    vol=round(float(v_[j]), 1), dist=round(float(C_[j] / PV_[j] - 1), 3), gap=round(float(gap_[j]), 3), far=round(float(far_[j]), 3), eps=fund_(j)[0], rev=fund_(j)[1], f=fund_(j)[2], mm=bool(fund_(j)[2] in ('A', 'B') and far_[j] >= -0.05), co=bool(CO_[j]), rev4=None if RG4_[j] != RG4_[j] else int(round(float(RG4_[j])*100)), pr=pr, why=' · '.join([x.get('grade', '') + '등급'] + pr) if x else '', ind=(SI.get(cols_[j]) or [''])[0])
    ci_ = {c: j for j, c in enumerate(cols_)}
    pegged_ = [x['s'] for x in MO['picks'] if peg_(ci_[x['s']])]; print('pegged (60일 범위 4% 미만) 제외:', pegged_)
    brk_ = [rw(ci_[x['s']], 'brk', x) for x in MO['picks'] if not peg_(ci_[x['s']])]
    setup_ = np.nan_to_num(last_(MG['tt'])).astype(bool) & (RS_ >= 70) & (np.nan_to_num(last_(MG['depth']), nan=9) <= 0.35)
    nr_ = setup_ & (np.nan_to_num(last_(MG['tight']), nan=9) <= 0.12) & (C_ >= PV_ * 0.97) & (C_ <= PV_)
    near_ = sorted([rw(j, 'near') for j in np.where(nr_)[0] if cols_[j] not in {x['s'] for x in brk_} and not peg_(j)], key=lambda x: (0 if x.get('co') else 1, 'ABCN'.index(x.get('f', 'N')), x['g'], -x['rs']))
    for x in near_: x['why'] = x['g'] + '등급 후보 · 피벗 돌파 기다림'
    near_ = sorted(near_, key=lambda x: -x['rs'])[:100]
    try:
        import fwd_est; print('전망(예상치) 붙음', fwd_est.attach(brk_ + near_), '/', len(brk_) + len(near_))
    except Exception as e: print('fwd est failed:', e)
    # 회사 판정(이익 먼저 → 가속 → 매출이 받쳐 줌 → 전망 → RS). A 살 후보 / B 지켜봄 / C 안 삼. company.py
    try:
        import company; print('회사 판정 A·B', company.attach(brk_ + near_, SQ))
        near_.sort(key=lambda x: ('ABLC'.index(x.get('cg', 'C')), x.get('nl', 0), -x['rs']))
    except Exception as e: print('company failed:', e)
    near_ = near_[:60]
    # 미너비니 추천 목록(focus): 오늘 돌파·돌파 직전만이 아니라, 추세가 살아 있고(추세 템플릿·RS 70↑·박스 깊이 35%↓) 회사가 살 후보(A)·지켜봄(B)인 종목 전부.
    # 자리(zone): near 피벗 3% 안 / base 베이스 만드는 중(피벗 3% 넘게 아래) / buy 피벗 위 5% 안(거래량 붙으면 아직 사는 자리) / ext 피벗 위 5% 넘음(쫓지 않고 다음 베이스)
    focus_ = []; brk3_ = []; buy4_ = False; brkq_ = []
    try:
        # v4 유형: 한 가지 기준 대신 유형을 먼저 가르고 유형마다 다른 기준으로 (company.judge_ty). 기관 선호주·새내기주는 추세 템플릿 밖에서도 후보에 넣음
        import re as _re, warnings as _w
        _cyc = _re.compile(r'Oil|Steel|Chemical|Mining|Metal Fab|Precious Metals|Marine|Auto Manu|Auto Parts|Homebuilding|Coal|Aluminum|Paper|Forest|Building (Prod|Mat)|Engineering & Construction', _re.I)
        _Cf = np.asarray(MG['C'].values if hasattr(MG['C'], 'values') else MG['C'], float); _Vf = np.asarray(MG['V'].values if hasattr(MG['V'], 'values') else MG['V'], float)
        with _w.catch_warnings(), np.errstate(all='ignore'):
            _w.simplefilter('ignore')
            dv_ = np.nan_to_num(np.nanmean((_Cf*_Vf)[k_-49:k_+1], axis=0)); dvr_ = (-dv_).argsort().argsort(); age_ = np.isfinite(_Cf[:k_+1]).sum(0)
            m50_ = np.nanmean(_Cf[k_-49:k_+1], axis=0); m50p_ = np.nanmean(_Cf[k_-54:k_-4], axis=0); m200_ = np.nanmean(_Cf[k_-199:k_+1], axis=0); m200p_ = np.nanmean(_Cf[k_-220:k_-20], axis=0)
            hi52_ = np.nanmax(H_[max(0, k_-251):k_+1], axis=0); t10_ = 1 - np.nanmin(L_[k_-10:k_], axis=0)/np.nanmax(H_[k_-10:k_], axis=0)
        ok_ = np.isfinite(C_) & np.isfinite(PV_) & (PV_ > 0) & np.isfinite(m50_) & (C_ > m50_) & (C_ >= hi52_*0.75)
        inst_ = (dvr_ < 100) & ok_ & (age_ >= 252) & (C_ > m200_) & (m200_ > m200p_)
        ipo_ = (age_ >= 45) & (age_ < 252) & ok_
        ty0_ = lambda j: 'ipo' if 30 <= age_[j] < 252 else 'inst' if dvr_[j] < 100 else 'cyc' if _cyc.search(INDM.get(cols_[j], '') or '') and 'Natural Gas Distribution' not in INDM.get(cols_[j], '') else None
        pool_ = [j for j in np.where(setup_ | inst_ | ipo_)[0] if not peg_(j)]
        fc_ = []
        for j in pool_:
            x = rw(j, 'near'); t0 = ty0_(j)
            if t0: x['ty0'] = t0
            if t0 == 'inst': x['iok'] = bool(inst_[j] or setup_[j]); x['it'] = bool(t10_[j] <= 0.08 and m50_[j] >= m50p_[j])
            if t0 == 'ipo': x['iok'] = bool(ipo_[j]); x['age'] = int(age_[j])
            if t0 is None and not setup_[j]: continue
            if t0 == 'cyc' and not setup_[j]: continue
            fc_.append(x)
        print('유형 후보', {q: sum(x.get('ty0') == q for x in fc_) for q in ('inst', 'cyc', 'ipo', None)})
        company.attach(fc_, SQ); fc_ = [x for x in fc_ if x['cg'] in 'ABL']          # 1차: 전망 없이
        print('추천 1차', len(fc_), '전망 붙음', fwd_est.attach(fc_)); company.attach(fc_, SQ)   # 2차: 전망 넣고 다시
        for x in fc_: x['zone'] = 'ext' if x['dist'] > 0.05 else 'buy' if x['dist'] > 0 else 'near' if x['dist'] >= -0.03 else 'base'
        # 사는 자리 여러 가지(연구실 v4/q2: 네 자리 모두 한 번 기대값이 비슷함): spot = rebuy 다시 사기 / pull 눌림 / cheat 미리 들어가는 자리 / low 더 일찍 들어가는 자리(로우 치트), sp = 넘어야 할 가격
        try:
            _A = lambda q: np.asarray(MG[q].values if hasattr(MG[q], 'values') else MG[q], dtype=float)
            _C, _H, _L, _V, _v5, _pv = _A('C'), _A('H'), _A('Lo'), _A('V'), _A('v50'), _A('piv'); _tg = np.nan_to_num(last_(MG['tight']), nan=9); buy4_ = True
            for x in fc_:
                j = ci_[x['s']]; t = k_; c, h, l, v, v5, pv = _C[:, j], _H[:, j], _L[:, j], _V[:, j], _v5[:, j], _pv[:, j]
                bs = [b for b in range(t-60, t+1) if c[b] > pv[b] and c[b-1] <= pv[b-1] and v[b] >= 1.4*v5[b]]
                # v4 사는 자리(연구실 v4/q3: 피벗 돌파 + 미리 들어가는 자리 + 다시 사기): 오늘 거래량 1.4배로 넘었나
                big = v[t] >= 1.4*v5[t]; q10 = float(np.nanmax(h[t-10:t])); b4 = None
                if big and _tg[j] <= 0.12 and c[t] > pv[t] and c[t-1] <= pv[t-1] and c[t] <= pv[t]*1.05: b4 = '피벗 돌파'
                elif big and 1 - np.nanmin(l[t-10:t])/q10 <= 0.10 and np.nanmean(v[t-10:t]) < v5[t] and c[t] > q10 and c[t-1] <= np.nanmax(h[t-11:t-1]) and c[t] <= q10*1.05 and pv[t]*0.90 <= q10 < pv[t]*0.999: b4 = '미리 들어가는 자리'
                elif big:
                    for b in [b for b in bs if b < t][::-1]:
                        f = next((d for d in range(b+1, min(b+21, t)) if c[d] < c[b]*0.93), None)
                        if f is None: continue
                        hh = float(np.nanmax(h[b:f+1]))
                        if c[t] > hh and not (c[f+1:t] > hh).any(): b4 = '다시 사기'
                        break
                # 유형별 '사는 날' 규칙은 넣지 않음: 20건에서는 3→11건이었지만 신호가 5배 잦아지고 백테스트가 나빠짐(연구실 v4/q9·q14). 아래 값들은 유형별 지켜볼 자리 표시에만 씀
                ty = x.get('ty'); m50 = float(np.nanmean(c[t-49:t+1])); hN = lambda n, e=t: float(np.nanmax(h[e-n:e])); tN = lambda n: 1 - float(np.nanmin(l[t-n:t]))/hN(n)
                cross = lambda n: c[t] > hN(n) and c[t-1] <= hN(n, t-1) and c[t] <= hN(n)*1.05
                inb = c[t] <= hN(30) and c[t] >= hN(60)*0.82 and c[t] >= float(np.nanmax(h[max(0, t-252):t]))*0.80
                if b4: x['v4'] = 1; x['pr'] = [b4]; x['stop'] = round(min(max(float(np.nanmin(l[t-9:t+1]))*0.99, c[t]*0.92), c[t]*0.97), 2); continue
                for b in bs[::-1]:                                             # 다시 사기: 돌파 뒤 20일 안에 -7% 손절 → 그 고점을 아직 다시 못 넘음
                    f = next((d for d in range(b+1, min(b+21, t+1)) if c[d] < c[b]*0.93), None)
                    if f is None: continue
                    hh = float(np.nanmax(h[b:f+1]))
                    if not (c[f+1:t+1] > hh).any() and c[t] >= hh*0.90: x['spot'] = 'rebuy'; x['sp'] = round(hh, 2)
                    break
                if x.get('spot'): continue
                # 더 일찍 들어가는 자리(책의 로우 치트 · 표시만, 사는 신호 아님 · 2026-12-12 해기): 3주 넘은 15~35% 깊이 베이스의 아래 3분의 1에서,
                # 저점을 찍고 돌아선 뒤 10일 좁게(10% 안) 거래량 줄며 쉬는 구간의 고점 바로 아래. 200일선 위. 후보가 50일선 위·52주 고점 25% 안이라 깊은 컵의 바닥은 안 잡힘
                try:
                    ib = t - 120 + int(np.nanargmax(h[t-120:t+1])); bh = float(h[ib]); il = ib + int(np.nanargmin(l[ib:t+1])); bl = float(l[il]); q = float(np.nanmax(h[t-9:t+1])); ql = float(np.nanmin(l[t-9:t+1]))
                    if (t - ib >= 15 and 0.15 <= 1 - bl/bh <= 0.35 and il <= t - 10 and ql > bl and 1 - ql/q <= 0.10 and np.nanmean(v[t-9:t+1]) < v5[t]
                            and (q - bl)/(bh - bl) <= 1/3 and q*0.97 <= c[t] <= q and c[t] > float(np.nanmean(c[t-199:t+1]))):
                        x['spot'] = 'low'; x['sp'] = round(q, 2); continue
                except Exception: pass
                if c[t] > m50 and inb:                                          # 유형별 지켜볼 자리: 좁은 구간 고점 바로 아래
                    if ty in ('inst', 'cyc') and tN(10) <= 0.12 and hN(10)*0.97 <= c[t] <= hN(10): x['spot'] = 'cheat'; x['sp'] = round(hN(10), 2); continue
                    if ty == 'turn' and tN(5) <= 0.08 and hN(5)*0.97 <= c[t] <= hN(5): x['spot'] = 'cheat'; x['sp'] = round(hN(5), 2); continue
                m20 = float(np.nanmean(c[t-19:t+1]))
                if bs and 3 <= t - bs[-1] <= 30 and c[t] >= pv[bs[-1]]*0.95 and c[t] <= pv[bs[-1]]*1.10 and l[t] <= m20*1.02 and np.nanmean(v[t-2:t+1]) < v5[t]:
                    x['spot'] = 'pull'; x['sp'] = round(float(h[t]), 2); continue   # 눌림: 돌파 뒤 거래량 줄며 20일선 근처 → 오늘 고가를 넘어 마감하면
                p10 = float(np.nanmax(h[t-9:t+1])); p30 = float(np.nanmax(h[t-29:t+1]))
                if 1 - np.nanmin(l[t-9:t+1])/p10 <= 0.10 and np.nanmean(v[t-9:t+1]) < v5[t] and p30*0.90 <= p10 < p30*0.999 and p10*0.97 <= c[t] <= p10:
                    x['spot'] = 'cheat'; x['sp'] = round(p10, 2)                  # 미리: 베이스 윗부분의 가장 좁은 10일 구간 고점
            print('자리', {q: sum(x.get('spot') == q for x in fc_) for q in ('rebuy', 'pull', 'cheat', 'low')})
        except Exception as e: print('spot failed:', e)
        # 새내기주: 1년 기준(200일선·52주 고저·RS)을 못 재므로 따로 본다. 50일선 위 · 상장 뒤 고점 25% 안 · 하루 거래대금 500만 달러↑. RS 칸에는 같은 기간(최대 6달) 수익률 순위를 넣음
        try:
            ip_ = []
            for s_, d_ in young.items():
                c = d_['Close'].values.astype(float); h = d_['High'].values.astype(float); l = d_['Low'].values.astype(float); v = d_['Volume'].values.astype(float); o = d_['Open'].values.astype(float); n = len(c)
                m50 = c[-50:].mean(); hiA = h.max(); v50 = v[-50:].mean(); pv = h[-31:-1].max()
                if not (c[-1] > m50 and c[-1] >= hiA*0.75 and c[-1] >= 5 and c[-1]*v50 >= 5e6 and h[-60:].max()/l[-60:].min()-1 >= 0.04): continue
                w = min(n-1, 126); ref = np.array([f['Close'].values[-1]/f['Close'].values[-1-w]-1 for f in frames.values()]); rs = int(round(float((ref < c[-1]/c[-1-w]-1).mean())*99))
                x = dict(s=s_, g='B', rs=rs, px=round(float(c[-1]), 2), piv=round(float(pv), 2), stop=round(float(l[-10:].min()*0.99), 2), sure=False, vol=round(float(v[-1]/v50), 1), dist=round(float(c[-1]/pv-1), 3), gap=round(float(o[-1]/c[-2]-1), 3), far=round(float(c[-2]/pv-1), 3),
                         eps=None, rev=None, f='N', mm=False, co=False, rev4=None, pr=[], why='', ind=INDM.get(s_, ''), ty0='ipo', iok=True, age=int(n))
                ip_.append(x)
            if ip_:
                company.attach(ip_, SQ); fwd_est.attach(ip_); company.attach(ip_, SQ)
                for x in ip_:
                    x['zone'] = 'ext' if x['dist'] > 0.05 else 'buy' if x['dist'] > 0 else 'near' if x['dist'] >= -0.03 else 'base'
                    if x['rh']: x['rev'] = x['rh'][-1]
                    if x['eh']: x['eps'] = x['eh'][-1]
                    if x['eh'] or x['rh']: x['f'] = 'C'
                    if x['cg'] in 'AB' and (x.get('b4') or (0 < x['dist'] <= 0.05 and x['far'] <= 0 and x['vol'] >= 1.4)): x['v4'] = 1; x['pr'] = [x.pop('b4', None) or '피벗 돌파']; x['stop'] = round(min(max(x['stop'], x['px']*0.92), x['px']*0.97), 2)
                for x in ip_: x.pop('b4', None)
                fc_ += [x for x in ip_ if x['cg'] in 'AB']
            print('새내기주', len(young), '중 통과', [(x['s'], x['cg'], x['age']) for x in ip_ if x['cg'] in 'AB'])
        except Exception as e: print('ipo failed:', e)
        focus_ = sorted([x for x in fc_ if x['cg'] in 'ABL'], key=lambda x: ('ABLC'.index(x['cg']), x.get('nl', 0), -x['rs']))
        _seen = set(); focus_ = [x for x in focus_ if not ((kk_ := (tuple(x['eh']), tuple(x['rh']), x.get('ind')) if x['eh'] else (x['s'],)) in _seen or _seen.add(kk_))][:200]   # 같은 회사의 다른 증권(유닛 등) 겹침 빼기
        if buy4_: brk3_ = brk_; brk_ = [x for x in focus_ if x.get('v4')]; print('v4 사는 종목', [(x['s'], x['cg'], x['pr'][0]) for x in brk_], '· v3 신호', [x['s'] for x in brk3_])
        # 총점으로 통과(2026-12-30): 거래량만 1.0~1.4배라 빠진 후보에 점수를 붙임. 미너비니 계좌만 71.4점 이상을 삼(앱 mmD). 다른 계좌·신호 목록은 그대로.
        try:
            import soft_score; brkq_ = soft_score.pick(focus_, brk_, frames, spy) if buy4_ else []; print('총점 후보', [(x['s'], x['vol'], x['sc']) for x in brkq_])
        except Exception as e: print('brkq failed:', e)
        print('미너비니 추천', [(x['s'], x['cg'], x['zone']) for x in focus_ if x['cg'] == 'A'], '지켜봄', sum(x['cg'] == 'B' for x in focus_), '차트 대장', sum(x['cg'] == 'L' for x in focus_)); print('유형별', {q: (sum(x.get('ty') == q for x in focus_), sum(x.get('ty') == q and x['cg'] == 'A' for x in focus_)) for q in ('lead', 'inst', 'cyc', 'turn', 'ipo')})
    except Exception as e: print('focus failed:', e)
    # 주가의 네 단계(scan/stage.py). 2026-12-06 해기 "미너비니 추천에 1단계도 보고하고, 지금 종목이 1단계인지 2단계인지도 알려줘"
    # sg = [단계, 모습]을 추천 줄마다 붙이고, st1 = 1단계에서 올라오는 종목(50일선 위 · 50일선 오름) 가운데 회사가 살 후보(A)·지켜봄(B)인 것.
    # 미너비니는 1단계에서 사지 않는다(2단계 확인 뒤에 삼) → st1은 사는 목록이 아니라 지켜볼 목록. 모델 계좌의 사는 규칙은 그대로.
    st1_ = []
    try:
        import stage, company, fwd_est
        SGa = stage.run(frames)   # 모델 자료(배당을 넣어 고친 값)로 먼저 대강: 4단계는 실제 값으로도 4단계라 후보에서 뺌
        _dv = lambda s: float((frames[s]['Close'].values[-50:] * frames[s]['Volume'].values[-50:]).mean())   # 최근 50일 하루 평균 거래대금
        _in = {x['s'] for x in focus_} | {x['s'] for x in brk_}
        rows = []
        for s_, r in SGa.items():
            if r['n'] == 4 or s_ not in ci_ or s_ in _in: continue
            j = ci_[s_]
            if not (np.isfinite(C_[j]) and np.isfinite(PV_[j]) and PV_[j] > 0) or peg_(j) or not _dv(s_) >= 5e6: continue   # 하루 거래대금 500만 달러↑(새내기주 기준과 같게)
            rows.append(rw(j, 'near'))
        company.attach(rows, SQ); rows = [x for x in rows if x['cg'] in 'AB']          # 이익 +25%↑인 회사만 (전망 없이 1차)
        RECS = brk_ + brk3_ + near_ + focus_
        SG_ = stage.run(stage.raw([x['s'] for x in rows] + [x['s'] for x in RECS]))     # 단계는 실제 값으로(앱과 같게)
        for x in RECS:
            r = SG_.get(x['s'])
            if r: x['sg'] = [r['n'], r['sub']]
        up1 = []
        for x in rows:
            r = SG_.get(x['s'])
            if r and r['n'] == 1 and r['sub'] in ('thr', 'up'): x.update(sg=[1, r['sub']], tp=r['tp'], miss=r['miss'], d50=r['d50'], d200=r['d200']); up1.append(x)
        fwd_est.attach(up1); company.attach(up1, SQ)                                    # 2차: 전망 넣고 다시
        # 순서: 회사가 좋은 것 먼저(A → B는 모자란 게 적은 순) → 추세 조건이 많이 맞은 순 → RS. 많으면 40개까지
        st1_ = sorted([x for x in up1 if x['cg'] in 'AB'], key=lambda x: ('AB'.index(x['cg']), x.get('nl', 0), -x['tp'], -x['rs']))[:40]
        for x in st1_: x['why'] = '1단계에서 올라오는 중 · 추세 조건 %d/7' % x['tp']
        print('단계: 회사 A·B', len(rows), '중 1단계에서 올라오는 종목', sum(1 for x in up1 if x['cg'] in 'AB'), '개 가운데', [(x['s'], x['cg'], x.get('nl', 0), x['sg'][1], x['tp']) for x in st1_], '· 추천 줄 단계', {q: sum(1 for x in focus_ if (x.get('sg') or [0])[0] == q) for q in (1, 2, 3, 4)})
    except Exception as e:
        import traceback; traceback.print_exc(); print('stage failed:', e)
    # bf: 이번 조정장에 들어선 날. 앞선 결과가 조정장이 아니었으면 오늘, 조정장이었으면 그때 적은 날을 이어 씀 (앱 '내 주식'이 손절선을 그날 한 번만 올리는 데 씀)
    try: _pm = json.loads(_AGP).get('mk') or {}
    except Exception: _pm = {}
    _bf = None if not MO['bad'] else _pm.get('bf') if _pm.get('bad') else MO['asof']
    json.dump(dict(asof=MO['asof'], model=1, ver=MO.get('ver'), mi=MO.get('mi'), mk=dict(ok=MO['ok'], bad=MO['bad'], sit=MO.get('sit'), since=MO.get('since'), bf=_bf), risk=MO['risk'], maxpos=MO['maxpos'], brk=brk_, brkq=brkq_, brk3=brk3_, buy4=buy4_, near=near_[:60], focus=focus_, st1=st1_, ppb=[], ppn=[],
                   watch=sorted(cols_[j] for j in np.where(setup_)[0]), brd=BRD), open(os.path.join(HERE, '..', 'public', 'trend', 'agrade.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print('model', MO['asof'], 'ok', MO['ok'], 'bad', MO['bad'], 'picks', len(brk_), 'near', len(near_), 'watch', int(setup_.sum()))
except Exception as e:
    import traceback; traceback.print_exc(); print('model failed:', e)
    try:
        if '"model":1' in globals().get('_AGP', ''):
            open(os.path.join(HERE, '..', 'public', 'trend', 'agrade.json'), 'w').write(_AGP); print('모델 실패 → 앞선 모델 결과를 그대로 둠')
    except Exception as e2: print('restore failed', e2)

# 7) 종목별 날짜 기록 (trend/hist.json): 스캔 후보 + 해기 목록(관심·내 주식) 종목의 하루 상태
HP = os.path.join(HERE, '..', 'public', 'trend', 'hist.json')
def chart_eval(s, d):
    H, Lw, C, V = d['High'].values, d['Low'].values, d['Close'].values, d['Volume'].values
    L = len(C) - 1; c = C[L]; cs = pd.Series(C)
    m50, m150, m200 = [cs.rolling(n).mean().values for n in (50, 150, 200)]
    tp = [c > m150[L] and c > m200[L], m150[L] > m200[L], m200[L] > m200[L - 22], m50[L] > m150[L] and m50[L] > m200[L],
          c > m50[L], c >= 1.3 * Lw[L - 251:].min(), c >= 0.75 * H[L - 251:].max()]
    n = int(sum(map(bool, tp)))
    a0 = max(0, L - 250)
    for i in range(a0, L - 2):
        if H[i] > H[a0]: a0 = i
    cons = []; lp = None
    for t, i, p in zig(H, Lw, a0, L):
        if t == 'P': lp = (i, p)
        elif lp: cons.append((lp[0], i, 1 - p / lp[1])); lp = None
    last = cons[-1] if cons else None
    pivot = H[last[0]] if last else H[a0]; dist = c / pivot - 1
    cross = -1
    for i in range(L, max(a0, L - 25), -1):
        if C[i] > pivot and C[i - 1] <= pivot: cross = i; break
    bvr = 0.0 if cross < 0 else float(V[cross] / V[max(0, cross - 50):cross].mean())
    stop = Lw[last[1]] if last else Lw[a0:].min(); risk = 1 - stop / max(c, pivot); rsr = RSR.get(s, 0)
    if n < 5: st = '조건 깨짐'
    elif dist > 0.05: st = '늦음'
    elif n < 7: st = '기다림'
    elif dist >= 0: st = '돌파' if (cross >= 0 and bvr >= 1.4 and rsr >= 70 and risk <= 0.10) else '돌파 확인 필요'
    elif dist >= -0.03 and last and last[2] <= 0.12: st = '피벗 코앞'
    else: st = '기다림'
    return dict(d=str(d.index[-1].date()), st=st, n=n, rs=rsr, piv=round(float(pivot), 2), dist=round(float(dist), 3), px=round(float(c), 2),
                vol=round(bvr, 2) if cross >= 0 else None)
try: track = get('https://bigtwo.dltkdrndl92.workers.dev/api/track').get('tickers', [])
except Exception as e: track = []; print('track fetch failed', e)
want = sorted(set(track) | {p['s'] for p in P + N})
miss_px = [s for s in want if s not in frames]
if miss_px:
    extra = dl(miss_px)
    for s in miss_px:
        try:
            d = extra[s].dropna() if isinstance(extra.columns, pd.MultiIndex) else extra.dropna()
            if len(d) >= 260: frames[s] = d
        except Exception: pass
try: HI = json.load(open(HP))
except Exception: HI = {}
for s in want:
    if s not in frames: continue
    try:
        e = chart_eval(s, frames[s])
        e['scan'] = 'pass' if any(p['s'] == s for p in P) else 'near' if any(p['s'] == s for p in N) else None
        rows = [r for r in HI.get(s, []) if r['d'] != e['d']] + [e]
        HI[s] = rows[-30:]
    except Exception as ex: print('hist', s, ex)
json.dump(HI, open(HP, 'w'), ensure_ascii=False, separators=(',', ':'))
print('hist', len(HI), 'tracked', len(track))
try:
    # 앱에 이름으로 보이는 추천 목록 전부 (focus = '오늘 미너비니가 고른 종목' 170개도. 12/03 해기 "한글이름 없는데도 있어": 전에는 brk·near만 받아 104개가 빠졌음)
    # watch(386개 티커)는 앱에 이름이 안 보여서 뺌. 내 관심·내 주식은 백업이 잠겨 서버가 모르니 앱이 네이버에서 찾아 기기에 기억(fillKo)
    try:
        AGJ = json.load(open(os.path.join(HERE, '..', 'public', 'trend', 'agrade.json')))
        want = list(want) + [x['s'] for k, v in AGJ.items() if k != 'watch' and isinstance(v, list) for x in v if isinstance(x, dict) and x.get('s')]
    except Exception: pass
    surge.ko_names(sorted(set(want)))
except Exception as e: print('names failed', e)
