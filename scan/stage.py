# 주가의 네 단계 (미너비니 1권 5장 '추세와 함께 거래하기') — 2026-12-06 해기 "미너비니 추천에 1단계도 보고하고, 지금 종목이 1단계인지 2단계인지도 알려줘"
# 책에 숫자 기준이 있는 건 2단계(추세 템플릿)뿐이다. 1·3·4단계는 책의 설명을 아래처럼 숫자로 옮겼다(옮긴 건 우리, 책 그대로가 아님):
#   2단계: 추세 템플릿 7개가 다 맞음 (앱 q.tp 와 같은 7개. RS는 단계가 아니라 고르기 기준이라 여기 안 넣음)
#   4단계: 가격이 200일선 아래 · 200일선이 한 달 전보다 내려감  (책: 대부분 200일선 아래에서 움직이고 200일선이 확실히 내림. 앱 내 주식 탭이 12/06 전부터 쓰던 기준과 같음)
#   그 사이(둘 다 아님)는 지난 200거래일 안에서 마지막으로 뚜렷했던 쪽을 본다:
#     내리다가 멈춤(마지막이 4단계) 또는 200일 동안 뚜렷한 적 없음 → 1단계 (책: 내린 뒤 200일선 근처에서 옆으로, 방치)
#     오르다가 멈춤(마지막이 2단계) → 200일선 위이고 200일선이 아직 오르면 2단계(쉬는 중), 아니면 3단계 (책: 200일선이 힘을 잃고 평평해짐, 가격이 200일선을 깨기도 함)
# 1단계 안의 모습(sub): 'thr' 문턱(50일선 위 · 50일선 오름 · 200일선 위) / 'up' 올라오는 중(50일선 위 · 50일선 오름) / 'base' 바닥 다지는 중
# 앱(index.html stageOf)이 같은 규칙을 2년 치 자료로 계산한다. 기억 200일 + 1년 창 252일 = 452일이라 2년 치(약 500일)로 똑같이 나온다.
# 가격은 배당을 넣어 고치지 않은 실제 값(raw)으로 잰다: 앱 차트가 실제 값이고, 미너비니도 실제 차트를 본다. 스캔의 모델 자료(frames)는 배당을 넣어 고친 값이라
# 배당이 큰 종목은 단계가 한 칸씩 좋게 나온다(12/06 59종목 중 9종목이 앱과 달랐음) → 단계를 붙일 종목만 raw()로 따로 받는다.
import numpy as np, pandas as pd

MEM = 200   # 마지막으로 뚜렷했던 단계를 찾아보는 기간(거래일)
SLOPE = 22  # 200일선이 '한 달 전'보다 오르나 내리나
M50UP = 10  # 50일선이 2주 전보다 오르나


def flags(c, h, l):
    """c·h·l: 한 종목의 종가·고가·저가(1차원). 날마다 [추세 템플릿 7개], 내리는 추세인가, 이동평균들을 돌려준다."""
    s = pd.Series(np.asarray(c, float))
    m50 = s.rolling(50).mean().values; m150 = s.rolling(150).mean().values; m200 = s.rolling(200).mean().values
    hi = pd.Series(np.asarray(h, float)).rolling(252, min_periods=1).max().values
    lo = pd.Series(np.asarray(l, float)).rolling(252, min_periods=1).min().values
    c = s.values; m200p = np.concatenate([np.full(SLOPE, np.nan), m200[:-SLOPE]])
    with np.errstate(invalid='ignore'):
        tp = np.array([(c > m150) & (c > m200), m150 > m200, m200 > m200p, (m50 > m150) & (m50 > m200), c > m50, c >= 1.3 * lo, c >= 0.75 * hi])
        down = (c < m200) & (m200 < m200p)
    ok = np.isfinite(m200p)
    return tp & ok, down & ok, ok, m50, m200, m200p


def stage_of(c, h, l):
    """오늘의 단계. {'n': 1~4, 'sub': 'thr'|'up'|'base'|'rest'|None, 'tp': 맞은 템플릿 수, 'miss': 빠진 조건 번호들, 'd50': 50일선 대비, 'd200': 200일선 대비} 또는 None(자료 부족)"""
    c = np.asarray(c, float); n = len(c)
    if n < 260: return None
    tp, down, ok, m50, m200, m200p = flags(c, h, l); t = n - 1
    if not ok[t]: return None
    up = tp.all(axis=0); cnt = int(tp[:, t].sum()); miss = [int(k) for k in np.where(~tp[:, t])[0]]
    o = dict(tp=cnt, miss=miss, d50=round(float(c[t] / m50[t] - 1), 3), d200=round(float(c[t] / m200[t] - 1), 3), sub=None)
    if up[t]: o['n'] = 2; return o
    if down[t]: o['n'] = 4; return o
    last = None
    for k in range(t - 1, max(t - MEM, 0) - 1, -1):
        if not ok[k]: break
        if up[k]: last = 2; break
        if down[k]: last = 4; break
    if last == 2:
        if c[t] > m200[t] and m200[t] >= m200p[t]: o['n'] = 2; o['sub'] = 'rest'
        else: o['n'] = 3
        return o
    o['n'] = 1; rising = c[t] > m50[t] and m50[t] > m50[t - M50UP]
    o['sub'] = 'thr' if rising and c[t] > m200[t] else 'up' if rising else 'base'
    return o


def raw(symbols, period='2y'):
    """배당을 넣어 고치지 않은 값(액면분할만 반영)으로 2년 치를 받는다. {티커: OHLCV DataFrame}"""
    import yfinance as yf
    out = {}; symbols = sorted(set(symbols))
    for i in range(0, len(symbols), 300):
        part = symbols[i:i + 300]
        try: d = yf.download(part, period=period, interval='1d', auto_adjust=False, group_by='ticker', threads=True, progress=False)
        except Exception as e: print('stage raw download failed:', e); continue
        for s in part:
            try:
                x = (d[s] if isinstance(d.columns, pd.MultiIndex) else d)[['Open', 'High', 'Low', 'Close', 'Volume']].dropna()
                if len(x) >= 260: out[s] = x
            except Exception: pass
    return out


def run(frames):
    """frames: {티커: OHLCV DataFrame}. {티커: stage_of 결과}"""
    out = {}
    for s, d in frames.items():
        try:
            r = stage_of(d['Close'].values, d['High'].values, d['Low'].values)
            if r: out[s] = r
        except Exception:
            pass
    return out


if __name__ == '__main__':
    # 빠른 점검: python3 scan/stage.py NVDA AAPL ...
    import sys
    for s in sys.argv[1:]:
        print(s, run(raw([s])).get(s))
