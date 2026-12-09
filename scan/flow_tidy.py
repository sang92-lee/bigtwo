# 물길 지도 중복 정리 (해기 2026-12-09 "중복 정리해"). flow_make.py·flow_study.py가 저장 직전에 부른다.
# 1) 반대 의견(dam)이나 공부한 내용(memo)에 쓴 글을 같은 물길의 '짚은 글'(who)에 또 넣지 않는다 — 화면에 같은 문장이 세 번 보였음
# 2) 같은 물길에서 갈래의 짚은 글과 물길 전체의 '누가 짚었나'에 같은 글이 있으면 갈래 쪽만 남긴다(갈래를 열면 둘이 같이 보임)
# 3) 물길 공부가 새 갈래에 붙이던 빈 문장은 뺀다 (공부 요약은 물길 전체의 'Claude 분석'에 이미 있음)
# 4) 이미 지도에 들어간 글은 후보(flows_cand.json)에서 뺀다 — 물길 공부가 같은 이야기를 '새 물길 후보'로 다시 고르지 않게
# 5) 같은 갈래에 같은 사건이 반대 의견 두 개로 들어간 건(사흘 안, 글이 60% 넘게 같음) 하나로 합치고 출처만 모은다 (솔리다임·LG에너지솔루션)
# 6) 'Claude 분석'은 날마다 비슷한 요약이 쌓여서, 한 자리에 가장 최근 것 하나만 둔다 (지난 공부는 flows_study.json에 다 있음)
# 7) 반대 의견의 출처 줄이 제목과 같은 문장이면 출처 줄의 문장은 빼고 이름만 둔다 (화면에 같은 문장이 바로 아래 또 보였음)
import re, datetime
BOILER = '물길을 스스로 공부하다 찾은 갈래예요'


def _g(t):
    t = re.sub(r'[^0-9A-Za-z가-힣]', '', t or ''); return {t[i:i + 2] for i in range(len(t) - 1)}


def _sim(a, b):
    A, B = _g(a), _g(b); return len(A & B) / min(len(A), len(B)) if A and B else 0


def _near(d1, d2, days=3):
    try: return abs((datetime.date.fromisoformat(d1[:10]) - datetime.date.fromisoformat(d2[:10])).days) <= days
    except Exception: return False


def map_urls(F):
    us = set()
    for f in F.get('flows') or []:
        for o in [f] + (f.get('br') or []):
            for w in o.get('who') or []: us.add(w.get('u'))
            for x in o.get('memo') or []: us.add(x.get('u'))
            for x in o.get('dam') or []:
                us.add(x.get('u'))
                for w in x.get('who') or []: us.add(w.get('u'))
    us.discard(None); us.discard('')
    return us


def tidy(F, cand=None):
    n = dict(dam=0, top=0, boiler=0, cand=0, dam2=0, claude=0)
    for f in F.get('flows') or []:
        P = [f] + (f.get('br') or [])
        for o in P:
            D = o.get('dam') or []; K = []
            for x in D:
                y = next((y for y in K if _near(y.get('d') or '', x.get('d') or '') and _sim(y.get('t'), x.get('t')) >= 0.6), None)
                if y is None: K.append(x); continue
                n['dam2'] += 1; us = {w.get('u') for w in y.get('who') or []}
                y['who'] = (y.get('who') or []) + [w for w in x.get('who') or [] if w.get('u') not in us]
                if not y.get('hit') and x.get('hit'): y['hit'] = x['hit']
            if len(K) != len(D): o['dam'] = K
            for x in K:
                for w in x.get('who') or []:
                    if w.get('t') and _sim(w['t'], x.get('t')) >= 0.8: del w['t']; n['same'] = n.get('same', 0) + 1
            C = [w for w in o.get('who') or [] if w.get('n') == 'Claude 분석']
            if len(C) > 1:
                top = max(C, key=lambda w: w.get('d') or ''); n['claude'] += len(C) - 1
                o['who'] = [w for w in o['who'] if w.get('n') != 'Claude 분석' or w is top]
        du = {w.get('u') for o in P for x in o.get('dam') or [] for w in (x.get('who') or []) + [x] if w.get('u')}
        dt = {y.get('t') for o in P for x in o.get('dam') or [] for y in [x] + (x.get('who') or []) if y.get('t')}
        mu = {x.get('u') for o in P for x in o.get('memo') or [] if x.get('u')}
        bu = {w.get('u') for b in f.get('br') or [] for w in b.get('who') or [] if w.get('u')}
        for o in P:
            W = o.get('who') or []
            K = []
            for w in W:
                u, t = w.get('u'), w.get('t')
                if t == BOILER: n['boiler'] += 1; continue
                if (u and (u in du or u in mu)) or (t and t in dt): n['dam'] += 1; continue
                if o is f and u and u in bu: n['top'] += 1; continue
                K.append(w)
            if len(K) != len(W): o['who'] = K
    if cand is not None:
        us = map_urls(F); k = [c for c in cand if not (c.get('u') and c['u'] in us)]
        n['cand'] = len(cand) - len(k); cand[:] = k
    return n
