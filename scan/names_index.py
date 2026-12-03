# 종목 이름표 (public/trend/names_all.json): 미국·한국 상장 종목의 한글 이름을 한 파일로 모아 앱이 검색할 때 바로 씀.
# 2026-12-03: 관심 탭 검색이 네이버 종목 찾기(자동완성)를 매번 불렀는데, 클라우드플레어에서 부르면 넷 중 하나꼴로 답이 없었음
# → 이름표를 앱에 실어 두고 거기서 먼저 찾음. 네이버 찾기는 이름표에 없는 종목(작은 미국 ETF·갓 상장)만.
# 출처: 네이버 증권 시가총액 목록(나스닥·뉴욕·아멕스 주식, 미국 ETF 큰 것 1,500개, 코스피·코스닥 — 국내 ETF는 코스피 목록에 들어 있음).
# 시가총액 큰 순서로 둠(검색 결과도 큰 회사부터). 우선주(티커에 'PR')처럼 앱이 가격을 못 읽는 것은 뺌.
# 모양: {"d": "2026-12-03", "x": [거래소 이름...], "l": [[티커, 이름, 거래소 번호, (한글로 읽은 별명)], ...]}
import json, os, subprocess, sys, datetime

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'trend', 'names_all.json')
SRC = [  # (주소 틀, 한 쪽 크기, 최대 쪽 수, 목록 이름, 한국 여부)
    ('https://api.stock.naver.com/stock/exchange/NASDAQ/marketValue?page=%d&pageSize=%d', 100, 80, 'stocks', False),
    ('https://api.stock.naver.com/stock/exchange/NYSE/marketValue?page=%d&pageSize=%d', 100, 80, 'stocks', False),
    ('https://api.stock.naver.com/stock/exchange/AMEX/marketValue?page=%d&pageSize=%d', 100, 80, 'stocks', False),
    ('https://api.stock.naver.com/etf/marketValue?page=%d&pageSize=%d', 60, 25, 'etfs', False),   # 미국 ETF: 큰 것 1,500개
    ('https://m.stock.naver.com/api/stocks/marketValue/KOSPI?page=%d&pageSize=%d', 100, 80, 'stocks', True),
    ('https://m.stock.naver.com/api/stocks/marketValue/KOSDAQ?page=%d&pageSize=%d', 100, 80, 'stocks', True),
]
X = ['나스닥', '뉴욕 거래소', '아멕스', '코스피', '코스닥']
XI = {'NSQ': 0, 'NYS': 1, 'AMX': 2, 'KS': 3, 'KQ': 4}
KRW = 1400.0   # 순서를 매기는 데만 씀(원 → 달러 어림)


# 영어 글자가 든 한국 종목 이름을 한글로 읽은 별명: 'LG화학' → '엘지화학', 'SK하이닉스' → '에스케이하이닉스', 'NAVER' → '네이버'
# (앱 검색이 이름과 별명 둘 다에서 찾음. 낱말로 읽는 이름은 WORD에, 나머지는 글자 하나씩 읽음)
ABC = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ', ['에이', '비', '씨', '디', '이', '에프', '지', '에이치', '아이', '제이', '케이', '엘', '엠', '엔', '오', '피', '큐', '알', '에스', '티', '유', '브이', '더블유', '엑스', '와이', '제트']))
WORD = {'NAVER': '네이버', 'POSCO': '포스코', 'SOOP': '숲', 'S-OIL': '에쓰오일', 'KAKAO': '카카오', 'TIGER': '타이거', 'KODEX': '코덱스', 'RISE': '라이즈', 'ACE': '에이스', 'SOL': '쏠', 'PLUS': '플러스', 'HANARO': '하나로', 'KOSEF': '코세프', 'ARIRANG': '아리랑', 'KBSTAR': '케이비스타', 'TIMEFOLIO': '타임폴리오', 'WON': '원'}


def alias(name):
    up = name.upper()
    if not any('A' <= c <= 'Z' for c in up): return ''
    out, i = [], 0
    while i < len(up):
        hit = next((w for w in sorted(WORD, key=len, reverse=True) if up.startswith(w, i) and not (i + len(w) < len(up) and 'A' <= up[i + len(w)] <= 'Z')), None)
        if hit: out.append(WORD[hit]); i += len(hit); continue
        c = up[i]
        out.append(ABC[c] if c in ABC else ('앤' if c == '&' else c)); i += 1
    return ''.join(out)


def get(u):
    for _ in range(3):
        try:
            r = subprocess.run(['curl', '-s', '-m', '15', '-A', 'Mozilla/5.0', u], capture_output=True, text=True)
            return json.loads(r.stdout)
        except Exception:
            pass
    return None


def num(v):
    try: return float(str(v).replace(',', ''))
    except Exception: return 0.0


def main():
    rows, seen, cnt = [], set(), {}
    for tpl, ps, maxp, key, kr in SRC:
        page, total, n = 1, None, 0
        while page <= maxp:
            d = get(tpl % (page, ps))
            st = (d or {}).get(key) or []
            if total is None: total = (d or {}).get('totalCount') or 0
            if not st: break
            for o in st:
                name = ' '.join((o.get('stockName') or '').split())
                ex = ((o.get('stockExchangeType') or {}).get('code') or '')
                if not name or ex not in XI: continue
                if kr:
                    code = (o.get('itemCode') or '').strip()
                    if not code: continue
                    s, mv = code + ('.KQ' if ex == 'KQ' else '.KS'), num(o.get('marketValueRaw')) / KRW
                    al = alias(name)
                else:
                    s = (o.get('symbolCode') or '').strip().upper()
                    al = ''
                    if ' ' in s:   # 'BRK B' → 'BRK-B'(야후 기호). 우선주('BAC PRL')·그 밖은 뺌
                        p = s.split()
                        if len(p) == 2 and len(p[1]) == 1: s = p[0] + '-' + p[1]
                        else: continue
                    s = s.replace('.', '-'); mv = num(o.get('marketValueRaw'))
                    if not s or not all(c.isalnum() or c == '-' for c in s): continue
                if s in seen: continue
                seen.add(s); rows.append((mv, [s, name, XI[ex]] + ([al] if al else []))); n += 1
            if page * ps >= total: break
            page += 1
        cnt[tpl.split('?')[0].split('/')[-2 if 'exchange' in tpl else -1] + ('(etf)' if key == 'etfs' else '')] = (n, total)
    rows.sort(key=lambda r: -r[0])
    L = [r[1] for r in rows]
    us = sum(1 for r in L if r[2] <= 2); krn = len(L) - us
    print('names index', cnt, 'us', us, 'kr', krn)
    # 반쯤만 받아졌으면(막힘) 앞선 파일을 그대로 둠
    if us < 5000 or krn < 3000:
        print('too few rows, keep previous file'); sys.exit(1)
    json.dump({'d': datetime.date.today().isoformat(), 'x': X, 'l': L}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('wrote', os.path.getsize(OUT), 'bytes', 'top', [r[0] for r in L[:12]])


if __name__ == '__main__':
    main()
