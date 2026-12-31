# SEC companyfacts → 분기 EPS·매출 (기간 끝, 처음 공시일, 값). 모델(model_bt.py)의 실적 가속에 쓴다.
import json, gzip, time, urllib.request, threading
from datetime import date
from concurrent.futures import ThreadPoolExecutor
UA = {'User-Agent': 'TrendTrainer research script contact@example.org', 'Accept-Encoding': 'gzip'}
EPSK = ['EarningsPerShareDiluted', 'EarningsPerShareBasic', 'EarningsPerShareBasicAndDiluted']
REVK = ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueGoodsNet']
lock = threading.Lock(); last = [0.0]
def get(url):
    with lock:
        w = 0.11 - (time.time() - last[0])
        if w > 0: time.sleep(w)
        last[0] = time.time()
    r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
    try: r = gzip.decompress(r)
    except OSError: pass
    return json.loads(r)
D = lambda s: date.fromisoformat(s)
def split_k(filed, sp):
    """공시한 뒤에 주식 분할이 있었으면 그때의 주당 이익을 지금 주식 수로 맞출 배수. 안 맞추면 분할한 회사의 이익이 꺾인 것으로 읽힘(애플 2020-08 4:1: 이듬해 +120%가 -45%로).
    2:1·3:2·1:10 같은 진짜 분할만. 야후는 회사를 떼어 낼 때도 1.272 같은 값을 '분할'로 적는데, 그건 주당 이익을 나누는 게 아님"""
    k = 1.0
    for d, r in sp or ():
        v = r if r >= 1 else 1 / r
        if d > filed and any(abs(v * q - round(v * q)) < .005 for q in (1, 2, 3, 4)): k *= r
    return k
def series(facts, keys, unitpref, sp=None):
    """회사가 공시 항목 이름을 바꾸기도 해서, 가장 최근 분기가 있는 항목을 쓴다. 같으면 keys에서 앞선 것.
    고른 분기보다 1년 넘게 새 연간 자료가 있으면 빈칸 (분기는 옛것뿐인 회사. VRSN: 2013년 이익이 최신으로 읽힘)"""
    out = []; yr = ''
    for k in keys:
        q, y = quarters(facts.get('us-gaap', {}).get(k), unitpref, sp); yr = max(yr, y)
        if q and (not out or q[-1][0] > out[-1][0]): out = q
    return [] if out and yr and (D(yr) - D(out[-1][0])).days > 366 else out
def quarters(f, unitpref, sp=None):
    """항목 하나의 분기 [(기간 끝, 공시일, 값)…]와 가장 새 연간 기간의 끝"""
    best = {}
    if f:
        for u, rows in f['units'].items():
            if not u.startswith(unitpref): continue
            for r in rows:
                if 'start' not in r or r.get('form') not in ('10-Q', '10-K', '10-Q/A', '10-K/A'): continue
                d = (D(r['end']) - D(r['start'])).days; key = (r['end'], 'Q' if 80 <= d <= 100 else 'Y' if 350 <= d <= 380 else None)
                if key[1] is None: continue
                if key not in best or r['filed'] < best[key][1]: best[key] = (r['val'] / split_k(r['filed'], sp), r['filed'], r['start'])
    Q = {e: (v, f) for (e, t), (v, f, s) in best.items() if t == 'Q'}
    for (e, t), (v, f, s) in best.items():   # Q4 만들기
        if t != 'Y' or e in Q: continue
        qs = [(qe, qv) for qe, (qv, qf) in Q.items() if s < qe < e]
        if len(qs) == 3: Q[e] = (v - sum(x[1] for x in qs), f)
    return sorted((e, f, v) for e, (v, f) in Q.items()), max((e for e, t in best if t == 'Y'), default='')
def one(s, T, sp=None):
    cik = T.get(s.replace('-', '.').upper()) or T.get(s.upper())
    try:
        j = get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json')['facts']
        return s, dict(eps=series(j, EPSK, 'USD/shares', sp), rev=series(j, REVK, 'USD'))
    except Exception as e:
        return s, None

def fetch(syms, splits=None):   # splits: {종목: [(분할일, 몇 배)…]}
    T = {v['ticker'].upper(): v['cik_str'] for v in get('https://www.sec.gov/files/company_tickers.json').values()}
    syms = [s for s in syms if s.replace('-', '.').upper() in T or s.upper() in T]
    OUT = {}
    with ThreadPoolExecutor(6) as ex:
        for s, r in ex.map(lambda x: one(x, T, (splits or {}).get(x)), syms):
            if r: OUT[s] = r
    return OUT
