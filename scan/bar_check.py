# 빈 가격 날 검사 (2026-12-24): 계좌를 운용하기 전에, 들고 있거나 주문 낸 종목의 최근 일봉에 빠진 날이 있는지 본다.
#   12/24 아침 07:40 운용 때 야후가 12/22 일봉을 빈칸으로 줬음 → 앱 가격 서버는 빈 줄을 버리고 12/23만 네이버 값으로 붙여서 가운데 하루가 빠짐
#   → '산 뒤 며칠째'를 하루 덜 세서 날짜별 확인(위반)이 틀린 날에 돌았음. 스캔의 빈칸 점검은 마지막 날만 봐서 못 잡았음.
#   차례: 앱 서버 일봉에서 빠진 날 찾기 → 야후에 바로 다시 물어 채우기(앱 서버는 저장본을 최대 2시간 쓰므로) → 그래도 빈칸이면 막음
#   야후에 그 날 줄 자체가 없는 종목은 거래가 멈췄던 날로 보고 막지 않음(알리기만). 한국 종목은 안 봄.
import datetime
import json
import re
import urllib.error
import urllib.parse
import urllib.request

import dev_server
import fresh_check

LOOK = 15   # 최근 거래일 수: 날짜별 확인이 산 뒤 10일째까지라 그보다 넉넉히
US = re.compile(r'^[A-Z][A-Z.\-]{0,6}$')
_YH = {}


def _get(url, ua, timeout=40):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': ua}), timeout=timeout) as r:
        return r.read()


def day(t):
    """미국 일봉 시각(장 시작) → 거래일"""
    return datetime.datetime.fromtimestamp(t - 5 * 3600, datetime.timezone.utc).strftime('%Y-%m-%d')


def want_days(asof, n=LOOK):
    """asof까지 최근 n거래일 (주말·쉬는 날 뺌)"""
    d, o = datetime.date.fromisoformat(asof), []
    while len(o) < n:
        if d.weekday() < 5 and d.isoformat() not in fresh_check.HOL:
            o.append(d.isoformat())
        d -= datetime.timedelta(days=1)
    return o[::-1]


def yahoo(s, fresh=False):
    """야후 최근 한 달 일봉 {날짜: 막대, 값이 비었으면 None}. 못 받으면 None"""
    if fresh or s not in _YH:
        try:
            r = json.loads(_get(f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?range=1mo&interval=1d', 'Mozilla/5.0'))['chart']['result'][0]
            q, o = r['indicators']['quote'][0], {}
            for i, t in enumerate(r.get('timestamp') or []):
                v = [q[k][i] for k in ('open', 'high', 'low', 'close')]
                o[day(t)] = None if None in v else [t] + [round(x, 4) for x in v] + [q['volume'][i] or 0]
            _YH[s] = o
        except Exception as e:  # noqa: BLE001
            print('야후에 다시 묻기 실패', s, str(e)[:80])
            _YH[s] = None
    return _YH[s]


def mend(s, bars, asof, fresh=False):
    """빠진 날을 야후 값으로 채움(bars를 고침) → (채운 날, 빈칸인 날, 줄이 없는 날)"""
    if not bars or not US.match(s):
        return [], [], []
    have = {day(b[0]) for b in bars}
    lost = [d for d in want_days(asof) if d > day(bars[0][0]) and d not in have]
    if not lost:
        return [], [], []
    y, ok, blank, none = yahoo(s, fresh), [], [], []
    for d in lost:
        if y is None or (d in y and y[d] is None):
            blank.append(d)
        elif d in y:
            bars.append(y[d])
            ok.append(d)
        else:
            none.append(d)
    bars.sort(key=lambda b: b[0])
    return ok, blank, none


def chart(s):
    return json.loads(_get(f'{dev_server.LIVE}/api/chart?s={urllib.parse.quote(s)}', 'Mozilla/5.0 tt-dev'))


def look(syms, asof, fresh=False):
    """종목마다 검사 → {종목: 끝내 빈 날들}. 값을 아예 못 받은 종목도 막음"""
    bad = {}
    for s in syms:
        try:
            ok, blank, none = mend(s, chart(s).get('bars') or [], asof, fresh)
        except Exception as e:  # noqa: BLE001
            bad[s] = ['못 받음 ' + str(e)[:40]]
            continue
        if ok:
            print('빈 날 채움', s, ok)
        if none:
            print('거래가 없던 날로 봄', s, none)
        if blank:
            bad[s] = blank
    return bad


def todo(S, asof):
    """아직 asof를 안 돌린 계좌의 보유·주문 종목(미국)"""
    A = [a for a in S.values() if isinstance(a, dict) and 'pos' in a and (a.get('asof') or '') < asof]
    return sorted({x['s'] for a in A for x in (a.get('pos') or []) + (a.get('pend') or []) if US.match(x['s'])})
