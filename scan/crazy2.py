# 크레이지2 계좌의 그날 후보 (2026-12-23 해기 "실제로는 갈아타기 + 3개 선정방식추가 해야" "앱에 넣어둘래? 크레이지 버전 2?") → crazy.json의 x2
#   크레이지 후보(xs)를 세 가지로 거름. 숫자는 맥에서 미리 적어 둔 시험 그대로고, 바꾸면 앞으로의 기록이 끊기니 해기가 정할 때만 바꾼다.
#   ① 물 높이: 그 종목이 걸린 갈래(물 높이가 가장 높은 것)가 살아 있음 = 상태 new·run, 높이 2 이상, 빠지는 중 아님. 지도에 없는 '추천 후보'는 그냥 통과
#   ② 이유: 그 물길을 공부한 적이 있으면 가장 새 판정이 found. 공부한 적이 없으면 통과
#   ③ 실적: 가장 새 분기 EPS와 매출이 둘 다 1년 전 같은 분기보다 큼 (SEC 공시, 200일 안의 것). 자료가 없으면 뺌
#   남은 것은 물길 바닥 → 물길 탄 주식 → 추천 후보, 같은 묶음 안에서는 물 높이가 높은 순
# 갈아타기는 앱(index.html czSwap)이 한다. x2를 못 만들면 그날 크레이지2는 미너비니 신호만 본다.
from datetime import date

import sec_q as S

WT = ['물길 바닥', '물길 탄 주식', '추천 후보']
REV2 = S.REVK + ['RevenuesNetOfInterestExpense', 'RevenueFromContractWithCustomer', 'RevenuesExcludingInterestAndDividends', 'SalesRevenueServicesNet', 'OperatingLeasesIncomeStatementLeaseRevenue']
D = date.fromisoformat


def flows(F):
    """종목 → 물 높이가 가장 높은 갈래: 높이 w, 물길 id, 살아 있나 on"""
    M = {}

    def ok(x):
        return x.get('st') in ('new', 'run') and (x.get('pw') or 0) >= 2 and x.get('tr') != 'down'
    for f in F.get('flows') or []:
        for b in f.get('br') or []:
            own = (b.get('pw') or 0) > 0
            w = (b.get('pw') if own else f.get('pw')) or 0
            on = ok(b) or (not own and ok(f))
            for c in b.get('cos') or []:
                k = (F.get('tk') or {}).get(c)
                if k and (k['s'] not in M or w > M[k['s']]['w']):
                    M[k['s']] = dict(w=w, id=f['id'], on=on)
    return M


def reason(i, studies, d):
    v = [(x['d'][:10], x.get('verdict')) for x in studies if x['id'] == i and x['d'][:10] <= d]
    return not v or max(v, key=lambda t: t[0])[1] == 'found'


def sec(ss, d):
    """분기 EPS·매출. 매출 이름이 특이해 비거나 옛것이면 다른 이름까지 넓혀 한 번 더"""
    end = lambda r: r[-1][0] if r else ''
    Q = S.fetch(ss)
    old = [s for s in ss if s not in Q or any(not Q[s][k] or (D(d) - D(end(Q[s][k]))).days > 140 for k in ('eps', 'rev'))]
    if old:
        T = {v['ticker'].upper(): v['cik_str'] for v in S.get('https://www.sec.gov/files/company_tickers.json').values()}
        for s in old:
            c = T.get(s.replace('-', '.').upper()) or T.get(s.upper())
            if not c:
                continue
            try:
                j = S.get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json')['facts']
            except Exception:
                continue
            Q[s] = dict(eps=max((S.series(j, [k], 'USD/shares') for k in S.EPSK), key=end), rev=max((S.series(j, [k], 'USD') for k in REV2), key=end))
    return Q


def earn(q, d):
    if not q:
        return None
    for k in ('eps', 'rev'):
        r = [x for x in q[k] if x[1] <= d]
        if not r or (D(d) - D(r[-1][0])).days > 200:
            return None
        y = [x for x in r if abs((D(r[-1][0]) - D(x[0])).days - 365) <= 12]
        if not y:
            return None
        if not r[-1][2] > y[-1][2]:
            return False
    return True


def pick(xs, F, studies, d, Q=None):
    M = flows(F)
    Q = sec(sorted({x['s'] for x in xs}), d) if Q is None else Q
    if xs and len(Q) < len(xs) * .5:   # SEC가 거의 안 온 날: 실적이 나쁜 게 아니라 자료가 없는 것
        raise RuntimeError(f'실적 자료가 {len(Q)}/{len(xs)}개만 옴')

    def ok(x):
        m = M.get(x['s'])
        if not (m['on'] if m else x['wt'] == '추천 후보'):
            return False
        return (not m or reason(m['id'], studies, d)) and earn(Q.get(x['s']), d) is True
    return sorted((x for x in xs if ok(x)), key=lambda x: (WT.index(x['wt']), -(M.get(x['s']) or {'w': 0})['w']))
