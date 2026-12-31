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


# ---------- 새로 찾은 회사 (co2, 해기 2026-12-31 "물길에 회사도 가져와야지") ----------
# 갈래(또는 물길)의 co2 = [{n 이름, s 코드, m us|kr, d 찾은 날, r 까닭, by 어디서, nb 새 갈래 이름, u 글 주소}]. 걸린 회사(cos)와 따로 두는 까닭:
#  ① 오르는 종목을 훑어 온 것이라 cos에 섞으면 물 높이와 '50일선 위 몇 개'가 저절로 부풂  ② 겨루기 계좌(미너비니·크레이지)의 후보가 바뀜.
#  지도에 보여 주고 기록만 한다(가격은 flows_px.py의 t2, 신호는 hits의 f2). 계좌가 고르는 데 쓸지는 1/8부터 쌓는 기록을 보고 해기가 정함
def cos_of(f, TK):
    """그 물길에 걸린 종목 코드 (갈래 회사 + 큰 주식)"""
    return {(TK.get(c) or {}).get('s') for c in list(f.get('big') or []) + [c for b in f.get('br') or [] for c in b.get('cos') or []]} - {None}


def co2_of(f):
    return [c for o in [f] + (f.get('br') or []) for c in o.get('co2') or []]


def all_syms(F):
    """지도에 있는 종목 코드 전부 (걸린 회사 + 새로 찾은 회사)"""
    TK = F.get('tk') or {}
    return {s for f in F.get('flows') or [] for s in cos_of(f, TK) | {c['s'] for c in co2_of(f)}}


KTAIL = re.compile(r'\s*(앤\s*케미컬스|파마슈티컬스|파머수티컬스|테크놀로지스|테크놀로지|인터내셔널|인코퍼레이티드|코퍼레이션|홀딩스|엔터테인먼트|컴퍼니|시스템즈|리미티드|그룹)$')


def co_name(s, ko, en=''):
    """지도에 적을 이름 '한글이름 TICK' (꼬리 떼기는 앱의 koShort와 같음). 한글 이름이 없으면 영어 이름, 그것도 없거나 코드와 같으면 코드만"""
    n = re.sub(r'\s+(Series [A-Z]|Class [A-Z]|ADR|REIT)$', '', ko or '') or re.sub(r',? (Inc|Corp|Corporation|Company|Ltd|Limited|plc|N[.]V|Holdings?|Group)[.]?(?= |$).*', '', en or '')[:22].strip()
    for _ in range(3):
        t = KTAIL.sub('', n)
        if len(n) <= 9 or t == n or len(t.replace(' ', '')) < 2: break
        n = t
    return s if not n or n == s else f'{n} {s}'


def why60(s, n=60):
    """새로 찾은 회사의 설명: n자 안, 문장 끝에서 끊음(중간에 잘린 글이 화면에 나오지 않게). '주가 숫자는 없음' 같은 문장은 뺌(가격은 옆에 따로 나옴)"""
    P = [p for p in re.split(r'(?<=[.!?])\s+', re.sub(r'\s+', ' ', str(s or '')).strip()) if p and '주가 숫자' not in p]; o = ''
    for p in P:
        if len((o + ' ' + p).strip()) > n: break
        o = (o + ' ' + p).strip()
    if not o and P: o = P[0][:n - 1].rsplit(' ', 1)[0].rstrip(' ,·(') + '…'
    return o.rstrip('.')


def put_co2(F, to, c):
    """to = '물길id' 또는 '물길id|갈래이름'. 그 물길에 이미 있는 종목이면 안 넣음. 넣었으면 1"""
    fid, _, bn = str(to).partition('|'); f = next((x for x in F.get('flows') or [] if x['id'] == fid), None)
    nm = lambda x: re.sub(r' [A-Z][A-Z.\-]{0,5}$', '', x.get('n') or '')   # A주·C주처럼 같은 회사의 다른 주식은 한 번만
    if not f or not c.get('s') or c['s'] in cos_of(f, F.get('tk') or {}) or any(x['s'] == c['s'] or (nm(x) and nm(x) == nm(c)) for x in co2_of(f)): return 0
    o = next((b for b in f.get('br') or [] if b['n'] == bn), None) if bn else None
    if o is None: o = f; c = dict(c, **({'nb': bn} if bn else {}))   # 갈래가 없으면 물길 전체에
    c = dict(c, r=why60(c.get('r')))
    o.setdefault('co2', []).append({k: c[k] for k in ('n', 's', 'm', 'd', 'r', 'by', 'nb', 'u') if c.get(k)}); return 1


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
    TK = F.get('tk') or {}
    for f in F.get('flows') or []:   # 새로 찾은 회사가 그 물길의 걸린 회사로 올라왔으면 co2에서 뺌
        on = cos_of(f, TK)
        for o in [f] + (f.get('br') or []):
            K = [c for c in o.get('co2') or [] if c['s'] not in on]
            if len(K) != len(o.get('co2') or []): n['up'] = n.get('up', 0) + len(o['co2']) - len(K); o['co2'] = K
            if 'co2' in o and not o['co2']: del o['co2']
    if cand is not None:
        us = map_urls(F); k = [c for c in cand if not (c.get('u') and c['u'] in us)]
        n['cand'] = len(cand) - len(k); cand[:] = k
    return n
