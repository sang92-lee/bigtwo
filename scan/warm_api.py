#!/usr/bin/env python3
"""스캔이 끝난 뒤, 앱이 쓸 종목의 가격 요청(/api/chart)을 미리 한 번씩 불러 둔다.

왜: 서버가 종목을 처음 볼 때는 실적 발표일을 나스닥에서 찾느라 2~3.5초가 걸린다(가격 자체는 0.1~0.3초).
한 번 찾은 날짜는 서버가 이틀 기억하므로, 아침에 미리 불러 두면 앱에서 처음 여는 종목도 0.5초 안에 뜬다.
(2026-12-03 마지막 검증에서 관심 탭 가격 요청이 4초 넘게 걸리는 게 잡혀서 만듦)

대상: 미너비니 추천(agrade.json의 focus·near·brk) + 물길 지도 종목(flows.json tk) + Claude 계좌 종목(claude.json) + 모든 목록의 관심·보유 종목(/api/track)
실패해도 스캔 결과에는 영향이 없다.
"""
import concurrent.futures
import json
import os
import time
import urllib.parse
import urllib.request

BASE = 'https://bigtwo.dltkdrndl92.workers.dev'
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'trend')
UA = {'User-Agent': 'Mozilla/5.0 trend-scan-warm'}


def load(name):
    try:
        with open(os.path.join(HERE, name), encoding='utf-8') as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return None


def symbols():
    out = []
    a = load('agrade.json') or {}
    for k in ('brk', 'focus', 'near', 'st1'):
        for x in a.get(k) or []:
            if isinstance(x, dict) and x.get('s'):
                out.append(x['s'])
    tk = (load('flows.json') or {}).get('tk') or {}
    for v in tk.values():
        s = v.get('s') if isinstance(v, dict) else v
        if isinstance(s, str) and s:
            out.append(s)
    c = load('claude.json') or {}
    for k in ('pos', 'picks', 'buy', 'hold'):
        for x in c.get(k) or []:
            s = x.get('s') if isinstance(x, dict) else x
            if isinstance(s, str) and s:
                out.append(s)
    try:
        req = urllib.request.Request(BASE + '/api/track', headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            out += json.load(r).get('tickers') or []
    except Exception as e:  # noqa: BLE001
        print('목록 종목을 못 받음:', e)
    out += ['SPY', 'KRW=X']
    seen, uniq = set(), []
    for s in out:
        s = str(s).upper().strip()
        if s and s not in seen and len(s) <= 12:
            seen.add(s)
            uniq.append(s)
    return uniq


def hit(s):
    t = time.time()
    try:
        req = urllib.request.Request(BASE + '/api/chart?s=' + urllib.parse.quote(s), headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            r.read()
            return s, time.time() - t, (r.headers.get('Server-Timing') or '')
    except Exception as e:  # noqa: BLE001
        return s, time.time() - t, 'ERR ' + str(e)[:60]


def main():
    syms = symbols()
    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        res = list(ex.map(hit, syms))
    new = [r for r in res if 'desc="net"' in r[2]]
    err = [r for r in res if r[2].startswith('ERR')]
    slow = sorted(res, key=lambda r: -r[1])[:5]
    print(f'{len(syms)}종목을 {time.time() - t0:.0f}초에 불러 둠 · 새로 찾은 실적 발표일 {len(new)}개 · 실패 {len(err)}개')
    print('가장 오래 걸린 것:', ', '.join(f'{s} {t:.1f}초' for s, t, _ in slow))
    if err:
        print('실패:', ', '.join(f'{s}({m[4:]})' for s, _, m in err[:10]))


if __name__ == '__main__':
    main()
