#!/usr/bin/env python3
"""모델 계좌마다 주문한 시각·산 시각·판 시각을 acct.json의 tm에 적는다 (2026-12-29 해기 "각 모델별로 주문 시간 판매 시간도 기록에").

계좌 규칙·매매 결과는 건드리지 않고 적기만 한다. acct_run.py가 운용·체결 결과를 쓰기 바로 전에 부른다.
  · 주문 시각(ot): 아침 운용이 주문(pend)을 만든 실제 한국 시각
  · 체결 시각(ft): 주문은 다음 장 시작가로 체결되므로 그날 장 시작 시각(미국 9:30 뉴욕 → 한국 시각, 한국 9:00). 규칙상 시각임
  · 손절선에 닿아 장중에 팔린 것은 일봉으로만 알아서 시각을 모름(ft 없음)
  · wt: 이 줄을 적은 실제 시각.  b:1 = 이 기능 전의 지난 매매를 나중에 채운 줄(주문 시각 모름)
"""
import datetime
from collections import Counter

try:
    from zoneinfo import ZoneInfo
    KST, NY = ZoneInfo('Asia/Seoul'), ZoneInfo('America/New_York')
except Exception:  # noqa: BLE001
    KST = NY = None

ACCTS = ('mm', 'cl', 'lab', 'labc', 'ch', 'cz', 'cz2')
KEEP = 2000


def now():
    return datetime.datetime.now(KST).strftime('%Y-%m-%dT%H:%M:%S+09:00') if KST else None


def open_at(s, d):
    """그 종목 시장이 d에 여는 시각 (한국 시각 글자)"""
    try:
        y, m, dd = (int(x) for x in d.split('-'))
        if s.endswith(('.KS', '.KQ')):
            t = datetime.datetime(y, m, dd, 9, 0, tzinfo=KST)
        else:
            t = datetime.datetime(y, m, dd, 9, 30, tzinfo=NY).astimezone(KST)
        return t.strftime('%Y-%m-%dT%H:%M:%S+09:00')
    except Exception:  # noqa: BLE001
        return None


def key(t):
    return (t[0], t[1], t[2], t[3], t[4])


def row(t, ot, ft, how, wt, back=False):
    r = {'d': t[0], 's': t[1], 'k': t[2], 'n': t[3], 'px': t[4], 'ot': ot, 'ft': ft, 'how': how, 'wt': wt}
    if back:
        r['b'] = 1
    return r


def stamp(old, new):
    """old: 앞선 acct.json(없으면 {}), new: 이번에 쓸 것. new를 고쳐서 돌려줌"""
    T = now()
    if not T:
        return new
    for a in ACCTS:
        A, O = new.get(a), (old or {}).get(a) or {}
        if not isinstance(A, dict):
            continue
        tr, otr = A.get('tr') or [], O.get('tr') or []
        tm = list(O.get('tm') or A.get('tm') or [])
        first = 'tm' not in O and 'tm' not in A
        if first:   # 지난 매매: 산 것은 늘 장 시작가 체결이라 그 시각, 판 것은 방식(주문·손절)을 몰라 시각 없음
            for t in otr:
                buy = t[2] == '매수'
                tm.append(row(t, None, open_at(t[1], t[0]) if buy else None, '지난 기록 · 장 시작가' if buy else '지난 기록 · 시각 모름', T, True))
        # 앞선 주문의 주문 시각 (종목·방향별)
        ots = {}
        for o in O.get('pend') or []:
            ots.setdefault((o.get('side'), o.get('s')), []).append(o.get('ot'))
        # 이번에 새로 생긴 매매
        have = Counter(key(t) for t in otr)
        for t in tr:
            k = key(t)
            if have[k] > 0:
                have[k] -= 1
                continue
            side = 'buy' if t[2] == '매수' else 'sell'
            q = ots.get((side, t[1]))
            if q:
                tm.append(row(t, q.pop(0), open_at(t[1], t[0]), '주문 체결 · 장 시작가', T))
            elif side == 'buy':
                tm.append(row(t, None, open_at(t[1], t[0]), '장 시작가 · 주문 시각 모름', T))
            else:
                tm.append(row(t, None, None, '장중 손절선 등 · 시각 모름', T))
        A['tm'] = tm[-KEEP:]
        # 새 주문에 주문 시각 (이미 있던 주문은 앞선 시각을 이어 줌)
        left = {}
        for o in O.get('pend') or []:
            left.setdefault((o.get('side'), o.get('s'), o.get('d')), []).append(o.get('ot'))
        for o in A.get('pend') or []:
            if o.get('ot'):
                continue
            q = left.get((o.get('side'), o.get('s'), o.get('d')))
            if q:   # 앞서부터 있던 주문: 그때 시각을 잇고, 그때 안 적혔으면 모르는 채로 둠
                v = q.pop(0)
                if v:
                    o['ot'] = v
            else:
                o['ot'] = T
    return new
