"""미너비니 계좌의 '총점으로 통과' 점수 (2026-12-30 해기 "1.4배 밑이면 무조건 안 산다는 아니잖아 · 다른 가중치가 좋으면 산다").
돌파 날 거래량이 50일 평균의 1.0~1.4배라 신호에서 빠진 후보를, 책이 강조한 항목의 총점으로 다시 본다.
가중치는 책·본인 말의 순서를 옮긴 둘째 판(trend-trainer/미너비니_가중치.md). 물길 4점은 앱이 더한다 → 여기 합은 92점 만점.
기준 71.4점 = 2026-11-30~12-29 실제 신호 30건의 가운데 점수(앱 mmD). 규칙 결과일 뿐, 매매 추천이 아니다.
"""
import numpy as np

CUT = 71.4
_cl = lambda v: max(0.0, min(1.0, float(v)))


def score(x, df, spy):
    """x: 추천 목록 한 줄(rs·eps·rev·eh·dist·vol), df: 그 종목 일봉(마지막 줄 = 신호 날), spy: SPY 일봉"""
    if df is None or len(df) < 130: return None
    c, h, l, v = (df[k].values.astype(float) for k in ('Close', 'High', 'Low', 'Volume'))
    sp = spy['Close'].reindex(df.index).values.astype(float); ok = ~np.isnan(sp); rl = c[ok] / sp[ok]
    v50 = v[-51:-1].mean() or 1.0
    w10 = 1 - l[-11:-1].min() / h[-11:-1].max(); dry = v[-11:-1].mean() / v50; dep = 1 - l[-61:-1].min() / h[-61:-1].max()
    lift = c[-1] / l[-252:].min() - 1; adv = c[-1] / l[-126:].min() - 1
    r = c[1:] / c[:-1] - 1; rr, vv = r[-50:], v[-50:]
    acc = int(((rr >= 0.02) & (vv >= 1.5 * v50)).sum()) - int(((rr <= -0.02) & (vv >= 1.5 * v50)).sum())
    upw = sum(1 if c[-1 - 5 * w] > c[-6 - 5 * w] else -1 for w in range(12))
    rlu = (0.5 * (rl[-1] > rl[-31]) + 0.5 * (rl[-1] > rl[-64])) if len(rl) > 64 else 0
    eh = x.get('eh') or []; has = x.get('eps') is not None
    fund = (10 * _cl(x['eps'] / 30) + 10 * _cl((x.get('rev') or 0) / 20) + 10 * (1 if len(eh) > 1 and None not in eh[-2:] and eh[-1] > eh[-2] else 0)) if has else 0
    return (14 * _cl((x['rs'] - 50) / 40) + 8 * rlu + 3 * _cl(lift / 0.3) + 3 * (upw > 0) + fund
            + 9 * _cl(1 - x['dist'] / 0.05) + 7 * _cl((1.0 - dry) / 0.4) + 6 * _cl((0.20 - w10) / 0.10) + 3 * _cl(x['vol'] / 1.4) + 2 * _cl((0.50 - dep) / 0.15) + 3 * _cl(adv / 0.3)
            + 4 * (1 if acc > 0 else 0.5 if acc == 0 else 0))


def pick(focus, brk, frames, spy):
    """신호에 없고, 다른 조건은 다 맞고, 거래량만 1.0~1.4배인 후보에 점수(sc)를 붙여 돌려준다"""
    have = {x['s'] for x in brk}; out = []
    for x in focus:
        if x['s'] in have or x.get('cg') not in ('A', 'B') or not (0 < x['dist'] <= 0.05) or x.get('far', 0) > 0 or not (1.0 <= x['vol'] < 1.4): continue
        try: sc = score(x, frames.get(x['s']), spy)
        except Exception: sc = None
        if sc is None: continue
        out.append(dict(x, v4=1, pr=['피벗 돌파'], sc=round(sc, 1), stop=round(min(max(x['stop'], x['px'] * 0.92), x['px'] * 0.97), 2)))
    return out
