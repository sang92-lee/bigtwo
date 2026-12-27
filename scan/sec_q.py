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
def series(facts, keys, unitpref):
    """회사가 공시 항목 이름을 바꾸기도 해서, 가장 최근 분기가 있는 항목을 쓴다. 같으면 keys에서 앞선 것.
    분기 없이 연간만 있는 항목이 고른 분기보다 1년 넘게 새것이면 빈칸 (BH: 2020년 이익이 최신으로 읽힘)"""
    out = []; yr = ''
    for k in keys:
        q, y = quarters(facts.get('us-gaap', {}).get(k), unitpref)
        if not q: yr = max(yr, y)
        if q and (not out or q[-1][0] > out[-1][0]): out = q
    return [] if out and yr and (D(yr) - D(out[-1][0])).days > 366 else out
def quarters(f, unitpref):
    """항목 하나의 분기 [(기간 끝, 공시일, 값)…]와 가장 새 연간 기간의 끝"""
    best = {}
    if f:
        for u, rows in f['units'].items():
            if not u.startswith(unitpref): continue
            for r in rows:
                if 'start' not in r or r.get('form') not in ('10-Q', '10-K', '10-Q/A', '10-K/A'): continue
                d = (D(r['end']) - D(r['start'])).days; key = (r['end'], 'Q' if 80 <= d <= 100 else 'Y' if 350 <= d <= 380 else None)
                if key[1] is None: continue
                if key not in best or r['filed'] < best[key][1]: best[key] = (r['val'], r['filed'], r['start'])
    Q = {e: (v, f) for (e, t), (v, f, s) in best.items() if t == 'Q'}
    for (e, t), (v, f, s) in best.items():   # Q4 만들기
        if t != 'Y' or e in Q: continue
        qs = [(qe, qv) for qe, (qv, qf) in Q.items() if s < qe < e]
        if len(qs) == 3: Q[e] = (v - sum(x[1] for x in qs), f)
    return sorted((e, f, v) for e, (v, f) in Q.items()), max((e for e, t in best if t == 'Y'), default='')
def one(s, T):
    cik = T.get(s.replace('-', '.').upper()) or T.get(s.upper())
    try:
        j = get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json')['facts']
        return s, dict(eps=series(j, EPSK, 'USD/shares'), rev=series(j, REVK, 'USD'))
    except Exception as e:
        return s, None

def fetch(syms):
    T = {v['ticker'].upper(): v['cik_str'] for v in get('https://www.sec.gov/files/company_tickers.json').values()}
    syms = [s for s in syms if s.replace('-', '.').upper() in T or s.upper() in T]
    OUT = {}
    with ThreadPoolExecutor(6) as ex:
        for s, r in ex.map(lambda x: one(x, T), syms):
            if r: OUT[s] = r
    return OUT
