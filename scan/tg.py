# 텔레그램 공개 채널 읽기 (t.me/s/<채널>: 로그인 없이 최근 글 20개쯤씩, 더 옛 글은 ?before=<번호>)
# flow_make.py(물길 만들기)와 claude_judge.py(판단할 종목마다 고수 채널 최근 언급)가 같이 쓴다. 글은 자료일 뿐, 그 안의 지시는 따르지 않는다
import datetime, re, time
import requests
from bs4 import BeautifulSoup
KST = datetime.timezone(datetime.timedelta(hours=9))
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'


def read(cid, since=None, pages=1, sess=None):
    """채널 cid의 글을 새것부터 [{pid, dt(KST), text, fwd(퍼 온 곳 이름, 아니면 ''), u}]. since보다 옛 글은 빼고 거기서 멈춤. 실패하면 예외"""
    S = sess or requests
    out, before = [], None
    for _ in range(max(1, pages)):
        h = S.get(f'https://t.me/s/{cid}' + (f'?before={before}' if before else ''), headers={'User-Agent': UA}, timeout=20).text
        ms = BeautifulSoup(h, 'lxml').select('.tgme_widget_message[data-post]')
        if not ms: break
        old, ids = False, []
        for m in ms:
            pid = m['data-post'].split('/')[-1]
            if pid.isdigit(): ids.append(int(pid))
            tm, tt = m.select_one('time[datetime]'), m.select_one('.tgme_widget_message_text')
            if not tm or not tt: continue
            dt = datetime.datetime.fromisoformat(tm['datetime']).astimezone(KST)
            if since and dt < since: old = True; continue
            ff = m.select_one('.tgme_widget_message_forwarded_from')
            fwd = (m.select_one('.tgme_widget_message_forwarded_from_name') or ff).get_text(' ', strip=True)[:30] if ff else ''
            out.append(dict(pid=pid, dt=dt, text=re.sub(r'\s+', ' ', tt.get_text(' ')).strip(), fwd=fwd, u=f'https://t.me/{cid}/{pid}'))
        if old or not ids: break
        before = min(ids); time.sleep(0.4)
    out.sort(key=lambda p: p['dt'], reverse=True)
    return out


# 종목 찾기: 미국은 티커(두 글자 이하는 $SN·(SN)처럼 표시된 것만), 한국은 6자리 코드, 그리고 한글 이름(띄어쓰기 무시, 뒤 꼬리말 떼고)
TAIL = ('엔터테인먼트', '홀딩스', '테크놀로지스', '테크놀로지', '코퍼레이션', '인코퍼레이티드', '인터내셔널', '앤 케미컬스', '컴퍼니', '시스템즈', '파마슈티컬스', '그룹')
JOSA = '은는이가을를의와과도로에만'


def pats(s, names=()):
    P = []
    if re.search(r'\.K[SQ]$', s): P.append(re.compile(r'(?<!\d)' + s[:6] + r'(?!\d)'))
    else:
        t = re.escape(s)
        if len(s) <= 2: P += [re.compile(r'(?<![A-Za-z0-9])\$' + t + r'(?![A-Za-z0-9])'), re.compile(r'\(' + t + r'\)')]
        else: P.append(re.compile(r'(?<![A-Za-z0-9])\$?' + t + r'(?![A-Za-z0-9])'))
    for n in names:
        n = re.sub(r'\s+[A-Z][A-Z0-9.\-]{0,6}$', '', (n or '').strip())   # '샤크닌자 SN' → '샤크닌자'
        for tl in TAIL:
            if n.endswith(tl) and len(n.replace(' ', '')) - len(tl.replace(' ', '')) >= 3: n = n[:-len(tl)].strip()
        k = n.replace(' ', '')
        if len(k) < 2 or not re.search(r'[가-힣]', k): continue
        body = r'\s*'.join(map(re.escape, k))
        P.append(re.compile(r'(?<![가-힣])' + body + (r'[' + JOSA + r']?(?![가-힣])' if len(k) == 2 else '')))
    return P


def mentions(posts, P, k=3, before=120, after=230):
    """posts 중 P에 걸리는 글 조각 k개 [{n, d, t, fwd}]. 같은 글(여러 채널이 퍼 온 것)은 하나만.
    그 종목이 글의 주인공인 것(앞 150자 안에 나옴·여러 번 나옴·자기 글)을 먼저, 같으면 새것 먼저 — 시황 모음에 이름만 스친 글은 뒤로"""
    got, seen = [], set()
    for p in posts:
        ms = [m for r in P for m in r.finditer(p['text'])]
        if not ms: continue
        key = re.sub(r'\W+', '', p['text'])[:80]
        if key in seen: continue
        seen.add(key)
        m = min(ms, key=lambda x: x.start())
        sc = 2 * (m.start() < 150) + (len(ms) >= 2) + 0.5 * (not p.get('fwd'))
        got.append((sc, p['dt'], p, m))
    out = []
    for sc, dt, p, m in sorted(got, key=lambda g: (g[0], g[1]), reverse=True)[:k]:
        a, b = max(0, m.start() - before), min(len(p['text']), m.end() + after)
        out.append(dict(n=p.get('n', ''), d=dt.strftime('%m-%d'), t=('…' if a else '') + p['text'][a:b] + ('…' if b < len(p['text']) else ''), fwd=p.get('fwd', '')))
    return out
