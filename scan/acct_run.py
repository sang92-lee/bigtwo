#!/usr/bin/env python3
"""미너비니(모델)·Claude 계좌를 하루 운용한다 (매일 아침 스캔·Claude 판단 뒤).

앱의 운용 규칙(index.html의 acctDay)을 그대로 쓰려고, 이 저장소 폴더를 띄운 검증용 서버(dev_server.py,
/api는 실제 사이트에 읽기만)에서 앱을 ?demo=acctrun 으로 열어 돌리고, 결과를 public/trend/acct.json에 쓴다.
주문은 그날 종가로 내고 다음 장 시작가로 체결한다(다음 날 아침 운용 때 적힘).

    pip install playwright && python -m playwright install chromium
    python scan/acct_run.py          # 아침: 체결 → 손절 → 팔기 규칙 → 살 주문
    python scan/acct_run.py --ask    # 크레이지2의 매도 판단에 넘길 모습만 cz2_ask.json에 (계좌는 안 바꿈)
    python scan/acct_run.py --fill   # 장 시작 뒤: 주문을 오늘 시작가로 체결만
    python scan/acct_run.py --q=rp=2026-11-27,2026-11-30 --q=st=2026-11-30   # 처음부터 다시 돌리기 (public/trend/_rp/에 날짜별 mkt·ag 자료)
"""
import json
import os
import sys
import threading
import http.server

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dev_server  # noqa: E402

OUT = os.path.join(HERE, '..', 'public', 'trend', 'acct.json')
PORT = 8766


def main():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), dev_server.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        logs = []
        pg.on('console', lambda m: logs.append(m.text) if m.type == 'error' else None)
        pg.goto(f'http://127.0.0.1:{PORT}/trend/?demo=acctrun' + ('&fill=1' if '--fill' in sys.argv else '&ask=1' if '--ask' in sys.argv else '') + ''.join('&' + x[4:] for x in sys.argv if x.startswith('--q=')), wait_until='domcontentloaded')
        pg.wait_for_function('window.__ACCT', timeout=300000)
        S = pg.evaluate('window.__ACCT')
        b.close()
    srv.shutdown()
    if not S or S.get('error'):
        print('계좌 운용 실패:', (S or {}).get('error'), '\n'.join(logs[-5:]))
        sys.exit(1)
    if '--ask' in sys.argv:
        q = S.get('ask')
        json.dump(q or {}, open(os.path.join(HERE, '..', 'public', 'trend', 'cz2_ask.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        print('매도 판단에 넘길 모습:', (q['asof'], [h['s'] for h in q['hold']]) if q else '없음 (오늘 것은 이미 돌았음)')
        return
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(S, f, ensure_ascii=False, separators=(',', ':'))
    for k, nm in (('mm', '미너비니'), ('cl', 'Claude'), ('lab', '시험 규칙'), ('ch', '도전자'), ('labc', 'Claude 쪽 시험 규칙'), ('cz', '크레이지'), ('cz2', '크레이지2')):
        if k not in S:
            continue
        A = S[k]
        last = (A['tl'] or [[None, []]])[-1]
        print(f"{nm}: {A['asof']} · 현금 {round(A['cash']):,} · 종목 {len(A['pos'])} · 주문 {len(A.get('pend') or [])}"
              + (f" · 판단 기다림 {A.get('wait')}" if A.get('wait') else ''))
        for t in last[1] if (last[0] == A['asof'] or (len(last) > 3 and last[3] == 'fill')) else []:
            print('   ', t)


if __name__ == '__main__':
    main()
