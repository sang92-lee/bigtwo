# 물길 지도 중복 정리 (해기 2026-12-09 "중복 정리해"). flow_make.py·flow_study.py가 저장 직전에 부른다.
# 1) 반대 의견(dam)이나 공부한 내용(memo)에 쓴 글을 같은 물길의 '짚은 글'(who)에 또 넣지 않는다 — 화면에 같은 문장이 세 번 보였음
# 2) 같은 물길에서 갈래의 짚은 글과 물길 전체의 '누가 짚었나'에 같은 글이 있으면 갈래 쪽만 남긴다(갈래를 열면 둘이 같이 보임)
# 3) 물길 공부가 새 갈래에 붙이던 빈 문장은 뺀다 (공부 요약은 물길 전체의 'Claude 분석'에 이미 있음)
# 4) 이미 지도에 들어간 글은 후보(flows_cand.json)에서 뺀다 — 물길 공부가 같은 이야기를 '새 물길 후보'로 다시 고르지 않게
# 5) 같은 갈래에 같은 사건이 반대 의견 두 개로 들어간 건(사흘 안, 글이 60% 넘게 같음) 하나로 합치고 출처만 모은다 (솔리다임·LG에너지솔루션)
# 6) 'Claude 분석'은 날마다 비슷한 요약이 쌓여서, 한 자리에 가장 최근 것 하나만 둔다 (지난 공부는 flows_study.json에 다 있음)
# 7) 반대 의견의 출처 줄이 제목과 같은 문장이면 출처 줄의 문장은 빼고 이름만 둔다 (화면에 같은 문장이 바로 아래 또 보였음)
# 8) 같은 갈래에서 여러 곳이 같은 내용을 짚었으면(이레 안, 글이 60% 넘게 같거나 48% 넘게 같고 같은 숫자를 말함) 가장 먼저 말한 곳 하나로 모으고,
#    나머지는 also에 출처로 붙인다 (해기 2026-12-09 "중복내용은 모으고 거기에 근거되는 자료 여러개"). 각 출처의 한 줄도 그대로 둔다
import re, datetime, json
BOILER = '물길을 스스로 공부하다 찾은 갈래예요'


def _g(t):
    t = re.sub(r'[^0-9A-Za-z가-힣]', '', t or ''); return {t[i:i + 2] for i in range(len(t) - 1)}


def _sim(a, b):
    A, B = _g(a), _g(b); return len(A & B) / min(len(A), len(B)) if A and B else 0


def _near(d1, d2, days=3):
    try: return abs((datetime.date.fromisoformat(d1[:10]) - datetime.date.fromisoformat(d2[:10])).days) <= days
    except Exception: return False


def _nums(t):
    return {x for x in re.findall(r'\d+\.\d+|\d{3,}', t or '') if not re.fullmatch(r'20\d\d', x)}


def _same(a, b):
    if not _near(a.get('d') or '', b.get('d') or '', 7): return False
    s = _sim(a.get('t'), b.get('t'))
    return s >= 0.6 or (s >= 0.48 and bool(_nums(a.get('t')) & _nums(b.get('t'))))


def group_who(W):
    """같은 내용 근거를 하나로: 가장 먼저 말한 곳이 앞, 나머지는 also. 이미 모인 것도 다시 넣어도 같은 결과"""
    flat = []
    for w in W:
        flat.append({k: v for k, v in w.items() if k != 'also'}); flat += [dict(a) for a in w.get('also') or []]
    n = len(flat); par = list(range(n))
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for i in range(n):
        for j in range(i + 1, n):
            if flat[i].get('n') != 'Claude 분석' and flat[j].get('n') != 'Claude 분석' and _same(flat[i], flat[j]): par[f(i)] = f(j)
    G = {}
    for i in range(n): G.setdefault(f(i), []).append(flat[i])
    out = []
    for g in G.values():   # 처음 나온 차례 그대로
        g = sorted(g, key=lambda w: (w.get('d') or '9'))
        seen = set(); uniq = []
        for w in g:
            k = w.get('u') or (w.get('n'), w.get('t'))
            if k in seen: continue
            seen.add(k); uniq.append(w)
        top = dict(uniq[0])
        if len(uniq) > 1: top['also'] = uniq[1:]
        out.append(top)
    return out


def map_urls(F):
    us = set()
    for f in F.get('flows') or []:
        for o in [f] + (f.get('br') or []):
            for w in o.get('who') or []:
                us.add(w.get('u'))
                for a in w.get('also') or []: us.add(a.get('u'))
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
            G = group_who(o.get('who') or [])
            if json.dumps(G, ensure_ascii=False, sort_keys=True) != json.dumps(o.get('who') or [], ensure_ascii=False, sort_keys=True):
                n['grp'] = n.get('grp', 0) + len(o.get('who') or []) - len(G); o['who'] = G
    if cand is not None:
        us = map_urls(F); k = [c for c in cand if not (c.get('u') and c['u'] in us)]
        n['cand'] = len(cand) - len(k); cand[:] = k
    return n
