# 모델 그대로 오늘 판단: 15년 백테스트한 model_bt.py 를 오늘 자료로 돌려 마지막 날의 판단만 꺼낸다.
# (백테스트와 스캔이 같은 코드 → 같은 종목을 고른다)
import io, os, json, contextlib, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SWAP = [
    ("import os; D = pickle.load(open(os.environ.get('PX', 'px3y.pkl'), 'rb'))", "import os; D = _D"),
    ("spy = yf.download('SPY', period=os.environ.get('PER', '6y'), auto_adjust=True, progress=False)", "spy = _SPY.copy()"),
    ("raw = subprocess.run(['curl', '-s', '-m', '60', '-A', 'Mozilla/5.0', 'https://api.nasdaq.com/api/screener/stocks?tableonly=true&download=true'], capture_output=True, text=True).stdout", "raw = _RAW"),
    ("Q = pickle.load(open('sec_q.pkl', 'rb'))", "Q = _Q"),
    ("_p.dump(dict(VW=VW,", "(dict(VW=VW,"),
]


def run(D, spy, raw, Q, log=None):
    """D: {티커: OHLCV DataFrame}, spy: SPY OHLCV, raw: 나스닥 목록 JSON 문자열, Q: SEC 분기 실적"""
    src = open(os.path.join(HERE, 'model_bt.py')).read()
    for a, b in SWAP:
        assert src.count(a) == 1, a[:50]; src = src.replace(a, b)
    src = src.replace("open('prof2_masks.pkl', 'wb'))", "None)")
    g = {'_D': D, '_SPY': spy, '_RAW': raw, '_Q': Q, '__name__': 'model'}
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(src, g)
        # 시뮬의 마지막 날 상태를 잡는다. '겹침 0 안 삼'(아홉 특징 중 하나도 없으면 안 삼)은 책에 출처가 없어 뺌 — 2026-12-18 해기 "빼", exp79: 500만↑ 비용 뒤 12.0 → 13.4%, 신호 +18%
        LAST = {}
        osim = g['sim']
        def sim(*a, **k):
            o = osim(*a, **k); LAST.update(OK=bool(g['OKm'][-1]), BAD=bool(g['BADm'][-1]), SG=g['SIGV'][-1].copy(), GA=g['GA'][-1].copy(), GB=g['GB'][-1].copy()); return o
        g['sim'] = sim
        # 백테스트 go()는 연도별 성적을 찍느라 2013~ 자료가 필요 → 매매 부분만 그대로
        def go(t, tstop=0, sure=None, sr=0.035, sw=0.5, lev=1.0, mode='always', **kw):
            g.update(TSTOP=tstop, TP=0, TR=g['TRL'], LEV=lev, LMODE=mode, SURE=sure, SR_RISK=sr, SR_W=sw)
            return sim(risk=kw.pop('risk', 0.0175), **kw)
        g['go'] = go
        g['JIT'] = 0
        g['eng'](drop=None, sure=g['V2_SURE'])
    if log: open(log, 'w').write(buf.getvalue())
    k = g['NI'] - 1; cols = g['cols']; CV, LV = g['CV'], g['LV']
    PR, SCORE = g['PR'], g['SCORE']; PPv = g['PPv']; MS = g['B3']['ms']
    picks = []
    for j in np.where(LAST['SG'] & (LAST['GA'] | LAST['GB']))[0]:
        e = float(CV[k, j]); stop = max(float(np.nanmin(LV[k-9:k+1, j]))*0.99, e*(1-MS))
        if stop >= e: stop = e*0.93
        sure = bool(g['V2_SURE'][k, j]) and LAST['OK']
        picks.append(dict(s=cols[j], grade='A' if LAST['GA'][j] else 'B', px=round(e, 2), stop=round(stop, 2), sure=sure,
                          rs=int(round(float(np.nan_to_num(g['RSR'].values[k, j])))), pr=[nm for nm, M in PR.items() if M[k, j]]))
    picks.sort(key=lambda x: (x['grade'], -x['rs']))
    # 미너비니 지수(0~100): 모델이 쓰는 시장 재료를 한 점수로. 지수 추세 45 + 대장주 돌파 수 25 + 돌파가 버티는 비율 20 + 팔로스루 데이 10
    pd = g['pd']; idx = g['idx']; S = g['spy']['Close'].reindex(idx).ffill(); m50 = S.rolling(50).mean(); m200 = S.rolling(200).mean()
    MI = ((S > m200).astype(float)*20 + (S > m50).astype(float)*15 + (m50 > m50.shift(10)).astype(float)*10
          + g['brd'].rolling(500, min_periods=120).rank(pct=True).fillna(0.5)*25
          + (1-np.minimum(pd.Series(g['FAILR'], index=idx)/0.6, 1))*20 + pd.Series(g['FTD'], index=idx).astype(float)*10).round(0)
    A63 = MI.rolling(63).mean(); n_ = min(250, len(MI)-1)
    mi = dict(now=int(MI.iloc[-1]), avg=int(round(float(A63.iloc[-1]))), prev=int(MI.iloc[-6]), d=[str(x.date()) for x in idx[-n_:]], s=[int(x) for x in MI.iloc[-n_:]],
              a=[None if x != x else int(round(float(x))) for x in A63.iloc[-n_:]], spy=[round(float(x), 2) for x in S.iloc[-n_:]])
    # 12/10 앱의 '미너비니와 같게 샀나'가 산 날 시장을 보게: 날마다 조정장(새로 안 사는 날, mk.bad와 같은 BADm)이었나 1/0, 날짜는 mi['d']와 같음
    try:
        bc = [int(bool(x)) for x in list(g['BADm'])[-n_:]]
        if len(bc) == len(mi['d']): mi['b'] = bc
    except Exception: pass
    sn = int(g['since'][-1]); sit = '조정장' if bool(g['BADc'][-1]) else '상승 초입' if sn <= 125 else '상승 중반' if sn < 320 else '끝물' if sn < 9999 else '혼조'
    return dict(mi=mi, sit=sit, since=sn if sn < 9999 else None, ver=g.get('MODEL_VERSION', '?'), asof=str(g['idx'][-1].date()), ok=LAST['OK'], bad=LAST['BAD'], risk=g['B3']['risk'], maxpos=g['B3']['mp'], picks=picks), g
