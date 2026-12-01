# 앞으로의 전망: 애널리스트 예상(야후) — 다음 분기·내년 매출과 이익이 작년 같은 때보다 얼마나 늘 것으로 보나.
# 미너비니는 지난 실적만이 아니라 가이던스·예상치를 본다. 과거 시점의 예상치는 없어서 백테스트는 못 하고, 오늘 후보에만 붙인다.
# fw: 'bad' 전망 꺾임(다음 분기 매출·내년 매출·내년 이익 중 하나라도 줄어듦) / 'good' 성장 이어짐(다음 분기 매출 +15%↑ · 내년 이익 +15%↑) / 'ok' 그 사이 / 없으면 안 붙임
def est(syms):
    import yfinance as yf
    out = {}
    for s in syms:
        try:
            t = yf.Ticker(s); r = t.revenue_estimate; e = t.earnings_estimate
            def g(df, row):
                try: v = float(df.loc[row]['growth']); return None if v != v else int(round(max(-9.99, min(9.99, v))*100))
                except Exception: return None
            d = dict(nqr=g(r, '+1q'), nyr=g(r, '+1y'), nqe=g(e, '+1q'), nye=g(e, '+1y'))
            if d['nqr'] is None and d['nyr'] is None and d['nye'] is None: continue
            neg = [v for v in (d['nqr'], d['nyr'], d['nye']) if v is not None and v < 0]
            d['fw'] = 'bad' if neg else 'good' if (d['nqr'] or 0) >= 15 and (d['nye'] or 0) >= 15 else 'ok'
            out[s] = d
        except Exception: pass
    return out
def attach(rows):
    E = est([x['s'] for x in rows])
    for x in rows:
        if x['s'] in E: x.update(E[x['s']])
    return len(E)
