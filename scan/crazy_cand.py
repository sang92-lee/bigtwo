# 크레이지 계좌의 그날 후보 (2026-12-22 해기 "몰기 한도를 크레이지로하자" "크레이지 미너비니 추가") → public/trend/crazy.json
#   xs : 미너비니 사는 신호(agrade.json brk) 다음에 볼 후보. 순서대로 물길 바닥 → 물길 탄 주식 → 추천 후보 돌파 [{s, px, stop, wt}]
#   hot: 센 업종(한 달 평균 상승률 상위 20%)에 드는 종목. 앱(czWho)이 먼저 사고 조정장에도 보통 크기로 삼
#   x2 : xs를 크레이지2 기준(물 높이·이유·실적, scan/crazy2.py)으로 거른 것
#   mp : xs 가운데 미너비니 자리에 온 것 + 그 피벗(piv). 앱의 미너비니 계좌가 미너비니 신호 다음에 봄 (2026-12-30 해기 "미너비니 바꿔봐 어플에 반영")
#   top: 센 업종 이름과 한 달 평균 상승률(보여 주기용)  ·  u: 업종 세기를 재는 종목들(새로 나온 이름은 더해짐)
# 규칙은 3주 시험(11/30~12/21)에서 굳힌 그대로. 숫자를 바꾸면 앞으로의 기록과 시험이 끊기니 해기가 정할 때만 바꾼다.
# 사고팔기는 앱(index.html acctRun)이 한다. 실패하면 앞선 파일이 남고, 날짜가 달라 앱은 그날 미너비니 신호만 본다.
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'public', 'trend')
LISTS = ('brk', 'brk3', 'near', 'focus', 'st1', 'watch', 'ppb', 'ppn')


def mean(a):
    return sum(a) / len(a)


def names(ag):
    return {x['s'] for k in LISTS for x in ag.get(k) or [] if isinstance(x, dict) and x.get('s')}


def fmap(F):
    """물길 지도: 종목 → 물 높이가 가장 높은 물길 이름 (갈래에 걸린 종목만)"""
    M = {}
    for f in F.get('flows') or []:
        for b in f.get('br') or []:
            w = (b.get('pw') if (b.get('pw') or 0) > 0 else f.get('pw')) or 0
            for c in b.get('cos') or []:
                k = (F.get('tk') or {}).get(c)
                if k and (k['s'] not in M or w > M[k['s']]['w']):
                    M[k['s']] = dict(w=w, k=f.get('short') or f.get('k'))
    return M


def ride(F, X):
    """앱 '물길 탄 주식'과 같은 목록·순서 (미국만)"""
    L, seen = [], set()
    for f in F.get('flows') or []:
        for b in (f.get('br') or []) + [{'cos': f.get('big') or []}]:
            for c in b.get('cos') or []:
                k = (F.get('tk') or {}).get(c)
                x = k and ((X.get('t') or {}).get(k['s']) or (X.get('t') or {}).get(c))
                if not x or k['s'] in seen:
                    continue
                seen.add(k['s'])
                if x.get('st') in ('ride', 'turn') or x.get('sp'):
                    L.append((not x.get('sp'), x['st'] != 'ride', -(x.get('r1m') or 0), k['s'], k['m']))
    L.sort(key=lambda o: o[:3])
    return [o[3] for o in L if o[4] == 'us']


def bottom(b):
    """물길 바닥: 1년 고점에서 50% 넘게 빠지고 바닥에서 5일 넘게 지난 뒤, 10일 고점을 평소 1.4배 거래량으로 처음 넘은 날"""
    n = len(b)
    if n < 252:
        return None
    o, h, l, c, v = zip(*[x[1:6] for x in b])
    C, v50 = c[-1], mean(v[-51:-1])
    if C < 5 or C * v50 < 5e6:
        return None
    a = n - 252 + max(range(252), key=lambda i: h[n - 252 + i])
    k = min(range(a, n), key=lambda i: l[i])
    if 1 - l[k] / h[a] >= .5 and n - 1 - k >= 5 and C > max(h[-11:-1]) and c[-2] <= max(h[-12:-2]) and v[-1] / v50 >= 1.4:
        return dict(px=round(C, 2), stop=round(max(min(l[-10:]) * .99, C * .92), 2))
    return None


def brk10(b):
    """추천 후보 돌파: 10일 고점을 처음 넘은 날"""
    if len(b) < 60:
        return None
    o, h, l, c, v = zip(*[x[1:6] for x in b])
    C = c[-1]
    if C < 5 or C * mean(v[-50:]) < 5e6 or not (C > max(h[-11:-1]) and c[-2] <= max(h[-12:-2])):
        return None
    return dict(px=round(C, 2), stop=round(max(min(l[-10:]) * .99, C * .92), 2))


def tmpl(b):
    """추세 조건 8줄 중 가격 7줄을 다 지나나 (앱 mkQ의 q.tp와 같은 식). 막대가 222개가 안 되면 200일선 방향을 못 재서 아님"""
    if len(b) < 222:
        return False
    c, w = [x[4] for x in b], b[-252:]
    m = lambda n, e=0: mean(c[len(c) - n - e:len(c) - e])
    C, m50, m150, m200 = c[-1], m(50), m(150), m(200)
    return (C > m150 and C > m200 and m150 > m200 and m200 > m(200, 22) and m50 > m150 and m50 > m200 and C > m50
            and C >= 1.3 * min(x[3] for x in w) and C >= .75 * max(x[2] for x in w))


def seat(b):
    """미너비니 자리: 추세 조건을 지난 종목이 20일 고점을 평소 1.4배 거래량으로 처음 넘고 아직 그 고점 5% 안 → 그 고점(피벗)"""
    if not tmpl(b):
        return None
    p, q, C = max(x[2] for x in b[-21:-1]), max(x[2] for x in b[-22:-2]), b[-1][4]
    return round(p, 2) if p < C <= p * 1.05 and b[-2][4] <= q and b[-1][5] >= 1.4 * mean([x[5] for x in b[-51:-1]]) else None


def pivots(xs, d, bars):
    """xs 순서 그대로, 자리에 온 것만 피벗을 붙여서"""
    L = [(x, seat([b for b in bars(x['s']) if b[0] <= d])) for x in xs]
    return [{**x, 'piv': p} for x, p in L if p]


def build(d, M, rd, focus, univ, ind, bars):
    """d 종가까지의 막대(bars(s) → [(날짜, 시, 고, 저, 종, 거래량)…])로 그날 후보와 센 업종"""
    B = {}

    def g(s):
        if s not in B:
            B[s] = [x for x in bars(s) if x[0] <= d]
        return B[s]

    def on(s):
        return g(s) and g(s)[-1][0] == d

    xs, seen = [], set()

    def put(s, o, wt):
        if o and s not in seen:
            seen.add(s)
            xs.append(dict(s=s, wt=wt, **o))

    for s in M:
        if not s.endswith(('.KS', '.KQ')) and on(s):
            put(s, bottom(g(s)), '물길 바닥')
    for s in rd:
        if on(s):
            C = g(s)[-1][4]
            put(s, dict(px=round(C, 2), stop=round(C * .95, 2)), '물길 탄 주식')
    for x in sorted(focus, key=lambda x: -(x.get('rs') or 0)):
        if on(x['s']):
            put(x['s'], brk10(g(x['s'])), '추천 후보')
    R, G = {}, collections.defaultdict(list)
    for s in univ:
        b = g(s)
        if len(b) < 30:
            continue
        k = '물길 ' + M[s]['k'] if s in M else ind.get(s)
        if k:
            R[s] = k
            G[k].append(b[-1][4] / b[-22][4] - 1)
    m = {k: mean(v) for k, v in G.items() if len(v) >= (3 if k.startswith('물길 ') else 5)}
    o = sorted(m, key=lambda k: -m[k])
    top = o[:max(1, round(len(o) * .2))]
    return dict(asof=d, xs=xs, hot=sorted(s for s, k in R.items() if k in top), top=[[k, round(100 * m[k], 1)] for k in top])


def main():
    import yfinance as yf
    rj = lambda p: json.load(open(p, encoding='utf-8'))
    ag, F, X = (rj(os.path.join(OUT, f)) for f in ('agrade.json', 'flows.json', 'flows_px.json'))
    old, ind = rj(os.path.join(OUT, 'crazy.json')), rj(os.path.join(HERE, 'universe_ind.json'))
    d, M = ag['asof'], fmap(F)
    rd = ride(F, X) if X.get('us') == d else []
    kr = lambda s: s.endswith(('.KS', '.KQ'))
    univ = sorted(s for s in set(old['u']) | names(ag) | set(M) if not kr(s))
    ss = sorted(set(univ) | set(rd))
    D = yf.download(ss, period='2y', interval='1d', auto_adjust=False, group_by='ticker', threads=True, progress=False)
    have = set(D.columns.get_level_values(0))

    def bars(s):
        if s not in have:
            return []
        x = D[s].dropna(subset=['Open', 'High', 'Low', 'Close'])
        return [(str(t.date()), *map(float, r)) for t, r in zip(x.index, x[['Open', 'High', 'Low', 'Close', 'Volume']].fillna(0).values)]

    ok = sum(1 for s in ss if any(b[0] == d for b in bars(s)[-3:]))
    if ok < .9 * len(ss):   # 야후가 최근 하루를 빈칸으로 주는 날: 반쪽 자료로 업종 세기를 재지 않음
        print(f'크레이지 후보: {d} 종가가 {ok}/{len(ss)}개만 와서 앞선 파일을 둠')
        sys.exit(3)
    J = build(d, M, rd, ag.get('focus') or [], univ, ind, bars)
    J['u'] = univ
    try:   # 미너비니 계좌: 같은 후보에서 책의 자리만. 실패하면 mp 없이 올리고 그날 미너비니 계좌는 미너비니 신호만 봄
        J['mp'] = pivots(J['xs'], d, bars)
        print('미너비니 자리', [(x['s'], x['piv']) for x in J['mp']])
    except Exception as e:
        print('미너비니 자리 재기 실패 (그날은 미너비니 신호만 봄):', type(e).__name__, e)
    try:   # 크레이지2: 같은 후보를 물 높이·이유·실적으로 거른 것. 실패하면 x2 없이 올리고 크레이지는 평소대로
        import crazy2
        J['x2'] = crazy2.pick(J['xs'], F, rj(os.path.join(OUT, 'flows_study.json')), d)
        print('크레이지2 후보', len(J['xs']), '→', len(J['x2']))
    except Exception as e:
        print('크레이지2 거르기 실패 (그날은 미너비니 신호만 봄):', type(e).__name__, e)
    json.dump(J, open(os.path.join(OUT, 'crazy.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('크레이지 후보', d, len(J['xs']), '개 · 센 업종', J['top'][:4])


if __name__ == '__main__':
    main()
