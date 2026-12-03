# 재미로 보는 급등주 해부: 최근 3개월 크게 오른 종목의 '오르기 직전' 모습을 규칙으로 뜯어본다.
# 결과를 보고 고른 사후 분석이라 추천도 근거도 아니다. daily_scan.py 가 frames·spy 를 넘겨 부른다.
import json, os, datetime
import numpy as np, pandas as pd

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'trend', 'surge.json')

def _zig(H, Lw, s, e, th=0.05):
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

def _rs(c):
    r = lambda k: c[-1] / c[max(0, len(c) - 1 - k)] - 1
    return 0.4 * r(63) + 0.2 * r(126) + 0.2 * r(189) + 0.2 * r(252)

def analyze(s, d, spy):
    O, H, Lw, C, V = (d[k].values for k in ('Open', 'High', 'Low', 'Close', 'Volume'))
    L = len(C) - 1
    if L < 330: return None
    w0 = L - 63
    lo = w0 + int(np.argmin(C[w0:L + 1]))
    # 출발일: 바닥 뒤 처음으로 40일 고점을 종가로 넘은 날
    b = -1
    for i in range(max(lo, w0), L + 1):
        if C[i] > H[i - 40:i].max(): b = i; break
    if b < 0 or b < 270: return None
    base = C[b - 1]; peak = int(b + np.argmax(C[b:L + 1]))
    run = C[peak] / base - 1
    if run < 0.4: return None
    av = V[b - 50:b].mean()
    bvr = float(V[b] / av) if av else 0.0
    gap = float(O[b] / C[b - 1] - 1)
    dry = float(V[b - 10:b].mean() / av) if av else 1.0
    cs = pd.Series(C[:b])
    m50, m150, m200 = [cs.rolling(n).mean().values for n in (50, 150, 200)]
    k = b - 1; c = C[k]
    tp = [c > m150[k] and c > m200[k], m150[k] > m200[k], m200[k] > m200[k - 22], m50[k] > m150[k] and m50[k] > m200[k],
          c > m50[k], c >= 1.3 * Lw[k - 251:k + 1].min(), c >= 0.75 * H[k - 251:k + 1].max()]
    n7 = int(sum(map(bool, tp)))
    a0 = b - 150 + int(np.argmax(H[b - 150:b - 5]))
    weeks = round((b - a0) / 5)
    depth = float(1 - Lw[a0:b].min() / H[a0])
    cons = []; lp = None
    for t, i, p in _zig(H, Lw, a0, b - 1):
        if t == 'P': lp = (i, p)
        elif lp: cons.append(round(float(1 - p / lp[1]), 3)); lp = None
    cons = cons[-5:]
    tight = len(cons) >= 2 and all(cons[j] < cons[j - 1] for j in range(1, len(cons))) and cons[-1] <= 0.12
    sc = spy['Close']; sk = sc.index.get_indexer([d.index[k]], method='nearest')[0]
    strong = bool(_rs(C[:k + 1]) > _rs(sc.values[:sk + 1]))
    if gap >= 0.08: kind, note = '갭 상승형', f'하루 만에 {gap * 100:.0f}% 뛰어서 시작했어요. 실적·뉴스 같은 깜짝 소식일 때가 많아서 규칙으로 미리 잡기는 어려워요.'
    elif n7 >= 6 and tight and bvr >= 1.4 and weeks >= 3: kind, note = '교과서형', f'{weeks}주 바닥에서 흔들림이 {len(cons)}번 줄어든 뒤 거래량 {bvr:.1f}배로 돌파했어요. 미너비니 규칙으로 잡을 수 있던 모양이에요.'
    elif n7 >= 6: kind, note = '추세 이어가기형', '이미 오르는 중인 주식이 잠깐 쉬었다가 다시 출발했어요. 조임이나 거래량 중 빠진 게 있었어요.'
    elif n7 <= 4: kind, note = '바닥 탈출형', '내리막이나 바닥에 있던 주식이 갑자기 방향을 틀었어요. 템플릿(2단계) 전이라 규칙으로는 아직 살 때가 아니었어요.'
    else: kind, note = '애매형', '조건이 반쯤 맞던 상태에서 출발했어요. 사후에 보면 쉬워 보여도 그때는 판단이 어려웠을 거예요.'
    st = b - 120
    rnd = lambda a: [round(float(x), 2) for x in a]
    return dict(s=s, d0=str(d.index[st].date()), d1=str(d.index[-1].date()), kind=kind, note=note, run=round(float(run), 3), now=round(float(C[L] / base - 1), 3), start=str(d.index[b].date()),
                days=int(peak - b), n7=n7, weeks=weeks, depth=round(depth, 3), cons=cons, tight=bool(tight), bvr=round(bvr, 2), dry=round(dry, 2),
                gap=round(gap, 3), strong=strong, b=b - st, c=rnd(C[st:]), v=[int(x) for x in V[st:] / 1000])

def setup_now(s, d, spy):
    # 오늘 기준 '교과서형 출발 직전' 모양: 템플릿 6~7, 3주+ 바닥, 조임, 거래량 마름, 피벗 바로 아래
    H, Lw, C, V = (d[k].values for k in ('High', 'Low', 'Close', 'Volume'))
    L = len(C) - 1
    if L < 300: return None
    cs = pd.Series(C); m50, m150, m200 = [cs.rolling(n).mean().values for n in (50, 150, 200)]; c = C[L]
    tp = [c > m150[L] and c > m200[L], m150[L] > m200[L], m200[L] > m200[L - 22], m50[L] > m150[L] and m50[L] > m200[L],
          c > m50[L], c >= 1.3 * Lw[L - 251:].min(), c >= 0.75 * H[L - 251:].max()]
    n7 = int(sum(map(bool, tp)))
    if n7 < 6: return None
    a0 = L - 150 + int(np.argmax(H[L - 150:L - 4]))
    weeks = round((L - a0) / 5); depth = float(1 - Lw[a0:L + 1].min() / H[a0])
    if weeks < 3 or depth > 0.35: return None
    cons = []; lp = None; piv = None
    for t, i, p in _zig(H, Lw, a0, L):
        if t == 'P': lp = (i, p)
        elif lp: cons.append(round(float(1 - p / lp[1]), 3)); piv = lp[1]; lp = None
    cons = cons[-5:]
    if len(cons) < 2 or not all(cons[j] < cons[j - 1] for j in range(1, len(cons))) or cons[-1] > 0.12: return None
    piv = float(H[a0:L].max()) if piv is None else float(piv)
    dist = c / piv - 1
    if not (-0.06 <= dist <= 0.0): return None
    av = V[L - 50:L].mean(); dry = float(V[L - 10:L + 1].mean() / av) if av else 1.0
    if dry > 0.9: return None
    strong = bool(_rs(C) > _rs(spy['Close'].values))
    uv = sum(V[i] for i in range(L - 49, L + 1) if C[i] > C[i - 1]); dv = sum(V[i] for i in range(L - 49, L + 1) if C[i] < C[i - 1])
    ud = float(uv / dv) if dv else 3.0
    tight5 = float(C[L - 4:L + 1].max() / C[L - 4:L + 1].min() - 1)
    pocket = False
    for i in range(L - 9, L + 1):
        dn = [V[j] for j in range(i - 10, i) if C[j] < C[j - 1]]
        if C[i] > C[i - 1] and dn and V[i] > max(dn) and C[i] > m50[i]: pocket = True
    sig = [('템플릿 7/7', n7 == 7), ('시장보다 강함', strong), ('거래량 바짝 마름', dry < 0.7), ('마지막 조임 6% 안', cons[-1] <= 0.06),
           ('피벗 3% 안', dist >= -0.03), ('매집(오른 날 거래량이 더 많음)', ud >= 1.3), ('최근 5일 조용한 마감', tight5 <= 0.03), ('포켓 피벗(조용히 큰 매수)', pocket)]
    score = sum(1 for _, ok in sig if ok)
    st = L - 120
    return dict(s=s, d0=str(d.index[st].date()), d1=str(d.index[-1].date()), n7=n7, weeks=weeks, depth=round(depth, 3), cons=cons, dry=round(dry, 2), strong=strong, piv=round(piv, 2),
                dist=round(float(dist), 3), px=round(float(c), 2), score=int(score), sig=[n for n, ok in sig if ok], ud=round(ud, 2), tight5=round(tight5, 3), c=[round(float(x), 2) for x in C[st:]], v=[int(x) for x in V[st:] / 1000])

def rebound_now(s, d, spy):
    # 규칙 밖 재미용: 52주 고점에서 40% 넘게 빠진 뒤 바닥에서 고개를 드는 종목
    H, Lw, C, V = (d[k].values for k in ('High', 'Low', 'Close', 'Volume'))
    L = len(C) - 1
    if L < 260: return None
    hi = float(H[L - 251:].max()); c = C[L]; fall = 1 - Lw[L - 251:].min() / hi
    if fall < 0.4: return None
    lo_i = L - 80 + int(np.argmin(Lw[L - 80:L + 1])); low = float(Lw[lo_i])
    up = c / low - 1; days = L - lo_i
    if up < 0.12 or days < 8: return None
    cs = pd.Series(C); m50 = cs.rolling(50).mean().values; m200 = cs.rolling(200).mean().values
    if c <= m50[L]: return None
    m50up = bool(m50[L] > m50[L - 10])
    hl = bool(Lw[L - 15:L + 1].min() > low * 1.04)  # 바닥을 다시 안 찍음(더 높은 저점)
    uv = sum(V[i] for i in range(L - 19, L + 1) if C[i] > C[i - 1]); dv = sum(V[i] for i in range(L - 19, L + 1) if C[i] < C[i - 1])
    ud = float(uv / dv) if dv else 3.0
    a200 = bool(c > m200[L])
    score = m50up + hl + (ud >= 1.3) + a200 + (up <= 0.5)
    st = L - 120
    return dict(s=s, fall=round(float(1 - c / hi), 3), maxfall=round(float(fall), 3), up=round(float(up), 3), days=int(days), m50up=m50up, hl=hl,
                ud=round(ud, 2), a200=a200, score=int(score), px=round(float(c), 2), low=round(low, 2), b=lo_i - st,
                c=[round(float(x), 2) for x in C[st:]], v=[int(x) for x in V[st:] / 1000])

BOWL = ['고점 대비 70% 넘게 폭락 (필수)', '바닥에서 아직 50% 안 오름 (필수)', '바닥 찍고 60일 넘게 다짐', '최근 거래량 바짝 마름', '매집(오른 날 거래량이 더 많음)', '최근 20일 20% 넘게 출렁임', '주가 $5 미만 (동전주)']
def bowl_now(s, d):
    # 급등 밥그릇: 5년치 미국 종목에서 '폭락 70%↑ + 바닥에서 10~50%'일 때 6개월 안 2배 30%, 7개 중 5개↑ 47%, 6개 56% (기본 4%)
    H, Lw, C, V = (d[k].values for k in ('High', 'Low', 'Close', 'Volume'))
    t = len(C) - 1
    if t < 260: return None
    lo_i = t - 252 + int(np.argmin(Lw[t - 252:t + 1])); lo = float(Lw[lo_i])
    hi_before = float(H[t - 252:lo_i + 1].max()); crash = 1 - lo / hi_before
    base_days = t - lo_i; off = C[t] / lo - 1
    if crash < 0.7 or not (0.1 <= off < 0.5): return None
    if H[lo_i:t + 1].max() / lo - 1 >= 0.6: return None  # 바닥 뒤 이미 60% 넘게 튀었던 건(발사 후 식은 것) 뺀다
    av = V[t - 50:t].mean(); dry = float(V[t - 9:t + 1].mean() / av) if av else 1.0
    uv = sum(V[i] for i in range(t - 49, t + 1) if C[i] > C[i - 1]); dv = sum(V[i] for i in range(t - 49, t + 1) if C[i] < C[i - 1])
    ud = float(uv / dv) if dv else 3.0
    rng = C[t - 19:t + 1].max() / C[t - 19:t + 1].min() - 1
    ok = [True, True, base_days >= 60, dry < 0.7, ud >= 1.2, rng >= 0.2, C[t] < 5]
    dvol = float(C[t] * av)
    bonus = [base_days >= 120, dvol < 2e6, ud >= 1.5, C[t] < 2, (float(V[t - 19:t + 1].max() / av) >= 2) if av else False, C[t] < C[t - 49:t + 1].mean()]
    tot = int(sum(map(bool, ok[2:]))) + int(sum(map(bool, bonus)))  # 기본 5 + 전문가 6 = 11점
    if tot < 4 or C[t] >= 5: return None
    n = int(sum(map(bool, ok)))
    st = t - 250
    return dict(s=s, d0=str(d.index[st].date()), d1=str(d.index[-1].date()), n=n, ok=[bool(x) for x in ok], crash=round(float(crash), 3), days=int(base_days), off=round(float(off), 3), rng=round(float(rng), 3),
                dry=round(dry, 2), ud=round(ud, 2), dvol=round(dvol), tot=tot, bonus=[bool(x) for x in bonus], px=round(float(C[t]), 2), low=round(lo, 2), hi=round(hi_before, 2), b=max(0, lo_i - st),
                c=[round(float(x), 2) for x in C[st:]], v=[int(x) for x in V[st:] / 1000])

def penny_bowl(spy):
    # 5달러 미만 종목(시총 5천만$ 이상, 하루 거래대금 50만$ 이상)에 밥그릇 7개를 돌린다. 메인 스캔은 $10 이상만 봐서 따로 받는다.
    import subprocess, re, yfinance as yf
    r = subprocess.run(['curl', '-s', '-m', '60', '-A', 'Mozilla/5.0', 'https://api.nasdaq.com/api/screener/stocks?tableonly=true&download=true'], capture_output=True, text=True)
    num = lambda x: float(str(x).replace('$', '').replace(',', '') or 0)
    rows = json.loads(r.stdout)['data']['rows']
    U = sorted({x['symbol'].strip() for x in rows if 0.5 <= num(x['lastsale']) < 5 and num(x['marketCap']) >= 5e7 and re.fullmatch(r'[A-Z]{1,5}', x['symbol'].strip())})
    out = []; sg = []; PX = {}
    for i in range(0, len(U), 300):
        part = U[i:i + 300]
        try: raw = yf.download(part, period='2y', interval='1d', auto_adjust=True, group_by='ticker', threads=True, progress=False)
        except Exception: continue
        for s in part:
            try:
                d = raw[s].dropna()
                if len(d): PX[s] = (float(d['Close'].values[-1]), float(d['Low'].values[-1]))
                if len(d) < 260 or (d['Close'].values[-20:] * d['Volume'].values[-20:]).mean() < 5e5: continue
                b = bowl_now(s, d)
                if b: out.append(b)
                if d['Close'].values[-1] < 3:
                    a = analyze(s, d, spy)
                    if a: a['penny'] = True; sg.append(a)
            except Exception: pass
    out.sort(key=lambda x: (-x['n'], -x['crash']))
    print('penny universe', len(U), 'bowl', [(x['s'], x['n']) for x in out[:15]])
    return out, len(U), sg, PX

NAMES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'trend', 'names_ko.json')
def ko_names(tickers):
    # 네이버 증권에서 한글 종목명을 받아 scan/names_ko.json 에 모아 둔다 (한 번 받은 건 다시 안 받음)
    import subprocess
    try: N = json.load(open(NAMES))
    except Exception: N = {}
    CP = NAMES.replace('names_ko', 'codes_nv')
    try: CD = json.load(open(CP))
    except Exception: CD = {}
    for t in tickers:
        if t in N and t in CD: continue
        if t.endswith(('.KS', '.KQ')): continue   # 한국 종목은 이 주소로 안 나옴(이름은 앱에서 찾을 때 기억)
        for suf in ('.O', '.N', '.K', '.A', ''):
            try:
                r = subprocess.run(['curl', '-s', '-m', '8', '-A', 'Mozilla/5.0', f'https://api.stock.naver.com/stock/{t}{suf}/basic'], capture_output=True, text=True)
                d = json.loads(r.stdout)
                if d.get('stockName'): N[t] = d['stockName']; CD[t] = d.get('reutersCode') or (t + suf); break
            except Exception: pass
    json.dump(N, open(NAMES, 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(CD, open(CP, 'w'), ensure_ascii=False, separators=(',', ':'))
    return N

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'trend', 'bowl_log.json')
def track_picks(bowl, PX, asof):
    # 뽑힌 날 가격을 적어 두고, 매일 지금 가격·최고·최저를 갱신한다 (손절 -30% 닿았는지, 2배 갔는지)
    try: G = json.load(open(LOG))
    except Exception: G = []
    have = {g['s'] for g in G if g.get('open', True)}
    for x in bowl:
        if x['s'] not in have: G.append(dict(s=x['s'], ko=x.get('ko'), d=asof, px=x['px'], tot=x.get('tot'), hi=x['px'], lo=x['px'], now=x['px'], open=True))
    for g in G:
        if not g.get('open', True) or g['s'] not in PX: continue
        c, l = PX[g['s']]
        g['now'] = round(c, 3); g['hi'] = round(max(g['hi'], c), 3); g['lo'] = round(min(g['lo'], l), 3)
        days = (datetime.date.fromisoformat(asof) - datetime.date.fromisoformat(g['d'])).days
        if g['lo'] <= g['px'] * 0.7: g['open'] = False; g['end'] = '손절 -30%'
        elif days >= 182: g['open'] = False; g['end'] = '6개월 끝'
    json.dump(G[-400:], open(LOG, 'w'), ensure_ascii=False, separators=(',', ':'))
    return G

def build(frames, spy, asof, made):
    out = []
    for s, d in frames.items():
        try:
            r = analyze(s, d, spy)
            if r: out.append(r)
        except Exception: pass
    cands = []
    for s, d in frames.items():
        try:
            r = setup_now(s, d, spy)
            if r: cands.append(r)
        except Exception: pass
    cands.sort(key=lambda x: (-x['score'], -x['dist']))
    for x in cands: x['max'] = 8
    reb = []
    for s, d in frames.items():
        try:
            r = rebound_now(s, d, spy)
            if r: reb.append(r)
        except Exception: pass
    reb.sort(key=lambda x: (-x['score'], -x['ud']))
    bowl = []
    for s, d in frames.items():
        try:
            r = bowl_now(s, d)
            if r: bowl.append(r)
        except Exception: pass
    bowl.sort(key=lambda x: (-x['n'], -x['crash']))
    out.sort(key=lambda x: -x['run'])
    try: pb, pu, psg, PX = penny_bowl(spy)
    except Exception as e: pb, pu, psg, PX = [], 0, [], {}; print('penny failed', e)
    psg.sort(key=lambda x: -x['run'])
    top = out[:15]
    cnt = {}
    for x in out[:40]: cnt[x['kind']] = cnt.get(x['kind'], 0) + 1
    res = dict(asof=asof, made=made, n=len(out), kinds=cnt, list=top, plist=psg[:10], setup=cands[:12], nsetup=len(cands), rebound=reb[:10], nreb=len(reb), bowl=sorted(bowl + pb, key=lambda x: (-x['tot'], x['off']))[:20], nbowl=len(bowl) + len(pb), bowlN=BOWL, npenny=pu)
    try:
        N = ko_names(sorted({x['s'] for k in ('list', 'plist', 'setup', 'bowl') for x in res.get(k) or []}))
        for k in ('list', 'plist', 'setup', 'bowl'):
            for x in res.get(k) or []:
                if N.get(x['s']): x['ko'] = N[x['s']]
                try: x['nv'] = json.load(open(NAMES.replace('names_ko', 'codes_nv'))).get(x['s'])
                except Exception: pass
    except Exception as e: print('names failed', e)
    try:
        import datetime
        G = track_picks(res['bowl'], PX, asof)
        res['log'] = dict(n=len(G), open=sum(1 for g in G if g.get('open', True)))
    except Exception as e: print('track failed', e)
    json.dump(res, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('surge', len(out), [x['s'] for x in top], 'setup', [x['s'] for x in cands[:12]], 'rebound', [x['s'] for x in reb[:10]], 'bowl', [(x['s'], x['n']) for x in bowl[:15]])
    return res

if __name__ == '__main__':
    # 따로 돌려보기: python scan/surge.py  (universe.txt 종목을 받아서 surge.json 만 만든다)
    import sys, time, datetime, warnings, yfinance as yf
    warnings.filterwarnings('ignore')
    U = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'universe.txt')).read().split()
    if len(sys.argv) > 1: U = U[:int(sys.argv[1])]
    frames = {}
    for i in range(0, len(U), 300):
        part = U[i:i + 300]
        raw = yf.download(part, period='2y', interval='1d', auto_adjust=True, group_by='ticker', threads=True, progress=False)
        for s in part:
            try:
                d = raw[s].dropna()
                if len(d) >= 260: frames[s] = d
            except Exception: pass
    spy = yf.download(['SPY'], period='2y', interval='1d', auto_adjust=True, group_by='ticker', progress=False)
    spy = spy['SPY'].dropna() if isinstance(spy.columns, pd.MultiIndex) else spy.dropna()
    asof = str(spy.index[-1].date())
    build(frames, spy, asof, datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC'))
