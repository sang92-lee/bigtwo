#!/usr/bin/env python3
"""미너비니(모델)·Claude 계좌를 하루 운용한다 (매일 아침 스캔·Claude 판단 뒤).

앱의 운용 규칙(index.html의 acctDay)을 그대로 쓰려고, 이 저장소 폴더를 띄운 검증용 서버(dev_server.py,
/api는 실제 사이트에 읽기만)에서 앱을 ?demo=acctrun 으로 열어 돌리고, 결과를 public/trend/acct.json에 쓴다.
주문은 그날 종가로 내고 다음 장 시작가로 체결한다(다음 날 아침 운용 때 적힘).

    pip install playwright && python -m playwright install chromium
    python scan/acct_run.py          # 아침: 체결 → 손절 → 팔기 규칙 → 살 주문
    python scan/acct_run.py --ask    # 크레이지2의 매도 판단에 넘길 모습만 cz2_ask.json에 (계좌는 안 바꿈)
    python scan/acct_run.py --fill   # 장 시작 뒤: 주문을 오늘 시작가로 체결만
    python scan/acct_run.py --check  # 운용 전에: 들고 있는 종목의 일봉에 빈 날이 있나. 있으면 4분씩 세 번 기다렸다 다시 받고, 끝내 비면 1로 끝남 (bar_check.py)
    python scan/acct_run.py --q=rp=2026-11-27,2026-11-30 --q=st=2026-11-30   # 처음부터 다시 돌리기 (public/trend/_rp/에 날짜별 mkt·ag 자료)
"""
import json
import os
import sys
import threading
import time
import http.server
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bar_check  # noqa: E402
import dev_server  # noqa: E402

OUT = os.path.join(HERE, '..', 'public', 'trend', 'acct.json')
PORT = 8766
WAIT, TRIES = 240, 4


class H(dev_server.H):
    """일봉에 빠진 날이 있으면 채워서 앱에 넘김 (2026-12-24, bar_check.py)"""
    asof = ''

    def proxy(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if not self.path.startswith('/api/chart?') or 'i' in q or not bar_check.US.match(q.get('s', [''])[0]):
            return super().proxy()
        s = q['s'][0]
        try:
            d = bar_check.chart(s)
            bar_check.mend(s, d.get('bars') or [], self.asof)
        except Exception:  # noqa: BLE001
            return super().proxy()
        body = json.dumps(d).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def blanks(tries=1):
    """아직 안 돌린 계좌의 종목에 끝내 빈 날이 있으면 {종목: 날들}"""
    S, bad = json.load(open(OUT, encoding='utf-8')), {}
    for k in range(tries):
        bad = bar_check.look(sorted(bad) or bar_check.todo(S, H.asof), H.asof, k > 0)
        if not bad:
            break
        print(f'빈 가격 날 ({k + 1}/{tries})', bad, flush=True)
        if k + 1 < tries:
            time.sleep(WAIT)
    return bad


def main():
    live = '--fill' not in sys.argv and not any(x.startswith('--q=') for x in sys.argv) and os.path.exists(OUT)   # 체결만·다시 돌리기는 검사 안 함
    if live:
        H.asof = json.load(open(os.path.join(os.path.dirname(OUT), 'agrade.json'), encoding='utf-8'))['asof']
        bad = blanks(TRIES if '--check' in sys.argv else 1)
        if bad:
            print('::error::가격이 빈 날이 있어 계좌 운용을 멈춤 (앞선 계좌 그대로):', ' · '.join(f"{s} {','.join(d)}" for s, d in bad.items()))
            sys.exit(1)
        if '--check' in sys.argv:
            print('빈 가격 날 없음', H.asof)
            return
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), H if live else dev_server.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(timezone_id='Asia/Seoul')   # 서버는 런던 시각이라 '한 날'이 하루 이르게 적혔음 (2026-12-25) → 폰과 같은 한국 시각으로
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
    if not any(x.startswith('--q=') for x in sys.argv):   # 주문·체결 시각 적기 (acct_times.py). 실패해도 계좌는 그대로 씀
        try:
            import acct_times
            S = acct_times.stamp(json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}, S)
        except Exception as e:  # noqa: BLE001
            print('주문·체결 시각 적기 실패 (계좌는 그대로):', e)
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
