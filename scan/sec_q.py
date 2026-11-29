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
    best = {}
    for k in keys:
        f = facts.get('us-gaap', {}).get(k)
        if not f: continue
        for u, rows in f['units'].items():
            if not u.startswith(unitpref): continue
            for r in rows:
                if 'start' not in r or r.get('form') not in ('10-Q', '10-K', '10-Q/A', '10-K/A'): continue
                d = (D(r['end']) - D(r['start'])).days; key = (r['end'], 'Q' if 80 <= d <= 100 else 'Y' if 350 <= d <= 380 else None)
                if key[1] is None: continue
                if key not in best or r['filed'] < best[key][1]: best[key] = (r['val'], r['filed'], r['start'])
        if best: break
    Q = {e: (v, f) for (e, t), (v, f, s) in best.items() if t == 'Q'}
    for (e, t), (v, f, s) in best.items():   # Q4 만들기
        if t != 'Y' or e in Q: continue
        qs = [(qe, qv) for qe, (qv, qf) in Q.items() if s < qe < e]
        if len(qs) == 3: Q[e] = (v - sum(x[1] for x in qs), f)
    return sorted((e, f, v) for e, (v, f) in Q.items())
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
