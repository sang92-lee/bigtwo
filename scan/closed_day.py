# 휴장일 (2026-12-25 "휴장일도 알게 해, 거래도 알아야 정확하지"): 목록은 public/trend/holidays.json 한 곳.
#   앱(index.html)과 서버(worker.js)에는 같은 목록이 한 줄로 들어 있고, 다르면 `same`이 1로 끝나 올리기를 막는다.
# 쓰는 법: python scan/closed_day.py fill|preopen|scan|judge   → 돌 필요가 있으면 'go=1', 쉬는 날이라 쉬면 'go=0' (GITHUB_OUTPUT에도 적음)
#          python scan/closed_day.py same                     → 세 곳의 목록이 같은지
# 이 판단이 실패하면 늘 go=1 (평소대로 돎).
import datetime
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
H = json.load(open(os.path.join(ROOT, 'public', 'trend', 'holidays.json'), encoding='utf-8'))
US, KR = set(H['us']), set(H['kr'])


def shut(mk, d):
    """그 시장이 그날(거래소 날짜) 쉬나: 주말이거나 휴장일"""
    return d.weekday() >= 5 or d.isoformat() in (KR if mk == 'kr' else US)


def next_open(mk, d):
    """거래소 날짜 d(글자) 다음 장이 열리는 때. 휴장일·주말은 건너뛰고 서머타임도 맞음"""
    n = datetime.date.fromisoformat(d) + datetime.timedelta(days=1)
    while shut(mk, n):
        n += datetime.timedelta(days=1)
    kr = mk == 'kr'
    return datetime.datetime(n.year, n.month, n.day, 9, 0 if kr else 30, tzinfo=ZoneInfo('Asia/Seoul' if kr else 'America/New_York'))


def last_us_weekday(ny):
    """뉴욕 시각으로 장이 끝나고 30분 지난 가장 최근 평일 (휴장일이어도 그대로)"""
    d = ny.date()
    if (ny.hour, ny.minute) < (16, 30):
        d -= datetime.timedelta(days=1)
    while d.weekday() >= 5:
        d -= datetime.timedelta(days=1)
    return d


def go(mode, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    ny, kst = now.astimezone(ZoneInfo('America/New_York')), now.astimezone(ZoneInfo('Asia/Seoul'))
    if mode in ('fill', 'preopen'):   # 한국 아침에 돌면 한국 장, 저녁·밤에 돌면 미국 장
        mk, d = ('kr', kst.date()) if 7 <= kst.hour < 16 else ('us', ny.date())
        return not shut(mk, d), f"{'한국' if mk == 'kr' else '미국'} {d}"
    d = last_us_weekday(ny)
    if mode == 'judge':
        return not shut('us', d), f'미국 {d}'
    return not (shut('us', d) and shut('kr', d)), f'미국·한국 {d}'   # scan: 한국 종목도 훑으니 둘 다 쉬었을 때만 쉼


def same():
    for f in ('public/trend/index.html', 'worker.js'):
        m = re.search(r'const HOLD=(\{.*?\});', open(os.path.join(ROOT, f), encoding='utf-8').read())
        x = json.loads(m.group(1)) if m else None
        if x != {'us': H['us'], 'kr': H['kr'], 'early': H['early']}:
            print('휴장일 목록이 holidays.json과 다름:', f)
            return False
    return True


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'same':
        sys.exit(0 if same() else 1)
    ok, why = go(mode)
    print(f"go={int(ok)}")
    print(why, '장이 있어요' if ok else '휴장이라 쉬어요')
    if os.environ.get('GITHUB_OUTPUT'):
        open(os.environ['GITHUB_OUTPUT'], 'a').write(f'go={int(ok)}\n')
