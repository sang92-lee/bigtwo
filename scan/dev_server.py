#!/usr/bin/env python3
"""올리기 전 검증용 서버.

public/ 폴더를 그대로 보여 주고, /api/* 는 실제 사이트에 물어서 그대로 돌려준다(읽기만: GET 말고는 받지 않음 → 실제 저장소를 건드리지 않음).
고친 화면을 올리기 전에 http://localhost:8765/trend/verify 로 마지막 검증을 돌릴 때 쓴다.

    python3 scan/dev_server.py [포트=8765]
"""
import http.server
import os
import sys
import urllib.error
import urllib.request

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public'))
LIVE = 'https://bigtwo.dltkdrndl92.workers.dev'


class H(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def do_GET(self):
        if self.path.startswith('/api/'):
            return self.proxy()
        p, _, q = self.path.partition('?')
        # 확장자 없는 주소(/trend/verify, /trend/design)는 같은 이름의 .html 로 (실제 사이트와 같게)
        if not os.path.splitext(p)[1] and not p.endswith('/') and os.path.isfile(os.path.join(ROOT, p.lstrip('/') + '.html')):
            self.path = p + '.html' + ('?' + q if q else '')
        return super().do_GET()

    def proxy(self):
        try:
            req = urllib.request.Request(LIVE + self.path, headers={'User-Agent': 'Mozilla/5.0 tt-dev'})
            with urllib.request.urlopen(req, timeout=40) as r:
                body, code, ct = r.read(), r.status, r.headers.get('Content-Type', 'application/json')
        except urllib.error.HTTPError as e:
            body, code, ct = e.read(), e.code, e.headers.get('Content-Type', 'application/json')
        except Exception as e:  # noqa: BLE001
            body, code, ct = str(e).encode(), 502, 'text/plain; charset=utf-8'
        self.send_response(code)
        self.send_header('Content-Type', ct)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), H)
    print(f'http://localhost:{port}/trend/  (검증: /trend/verify)', flush=True)
    srv.serve_forever()
