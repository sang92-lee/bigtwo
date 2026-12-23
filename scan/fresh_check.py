# 날짜 점검 (2026-12-18, 해기 "이런 문제가 자꾸 나오네"):
# 바깥 자료가 한 번 삐끗하면 스캔이 어제 파일을 조용히 그대로 두고 넘어가서(12/1·12/3 판다스, 12/16 야후 빈칸, 12/18 나스닥 목록),
# 앱에서 '판단 늦음'을 해기가 먼저 보게 됨 → 스캔이 스스로 날짜를 재서 다르면 한 번 더 돌고, 그래도 다르면 작업을 빨갛게 끝낸다.
# 쓰는 법: python scan/fresh_check.py scan   (스캔 직후: 가격·업종·모델 신호)
#          python scan/fresh_check.py all    (맨 끝: 위 + 두 계좌)
# 다 맞으면 0, 하나라도 멈춰 있으면 1로 끝남. 파일은 고치지 않는다.
import json, os, sys, datetime
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(HERE, '..', 'public', 'trend')
# 뉴욕 증시 쉬는 날 (2026년 남은 날 ~ 2027년). 해가 바뀌면 덧붙인다. 빠지면 쉬는 날 다음 아침에 한 번 헛경고가 날 뿐
HOL = {'2026-12-25', '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05',
       '2027-09-06', '2027-11-25', '2027-12-24'}

def want(now=None):
    """지금 나와 있어야 할 종가 날짜: 뉴욕 시각으로 장이 끝나고 30분 지난 가장 최근 거래일"""
    n = now or datetime.datetime.now(ZoneInfo('America/New_York'))
    d = n.date()
    if (n.hour, n.minute) < (16, 30): d -= datetime.timedelta(days=1)
    while d.weekday() >= 5 or d.isoformat() in HOL: d -= datetime.timedelta(days=1)
    return d.isoformat()

def asof(f, *path):
    try:
        x = json.load(open(os.path.join(T, f)))
        for p in path: x = x[p]
        return str(x.get('asof') or '')
    except Exception as e:
        return '못 읽음(%s)' % type(e).__name__

def check(mode, now=None):
    w = want(now)
    L = [('가격 스캔', asof('scan.json')), ('업종 순위', asof('ind.json')), ('모델 신호', asof('agrade.json'))]
    if mode == 'all':
        L += [('미너비니 계좌', asof('acct.json', 'mm')), ('Claude 계좌', asof('acct.json', 'cl'))]
        try:
            for k, n in (('ch', '도전자 계좌'), ('cz', '크레이지 계좌'), ('cz2', '크레이지2 계좌')):
                if k in json.load(open(os.path.join(T, 'acct.json'))): L.append((n, asof('acct.json', k)))   # 생긴 뒤부터만 잼
        except Exception: pass
        try: L.append(('물길 가격(미국)', str(json.load(open(os.path.join(T, 'flows_px.json'))).get('us') or '')))   # 센 물길 신호가 이 날짜로 나옴
        except Exception as e: L.append(('물길 가격(미국)', '못 읽음(%s)' % type(e).__name__))
    bad = [(k, a) for k, a in L if not (a[:2] == '20' and a[:10] >= w)]   # 더 새 날짜(장중에 돌린 날)는 멈춘 게 아님
    try:   # 야후가 최근 하루를 빈칸으로 준 종목이 20개 중 1개를 넘으면 그날 신호는 반쪽
        s = json.load(open(os.path.join(T, 'scan.json'))); st, n = s.get('stale') or 0, s.get('n') or 0
        if n and st > 0.05 * n: bad.append(('최근 하루가 빈 종목', '%d/%d개' % (st, n)))
    except Exception: pass
    return w, bad

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'scan'
    w, bad = check(mode)
    if not bad: print('날짜 점검: 모두 %s 종가' % w); sys.exit(0)
    print('날짜 점검: %s 종가여야 하는데 멈춘 곳 → %s' % (w, ' · '.join('%s %s' % b for b in bad)))
    sys.exit(1)
