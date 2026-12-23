# 크레이지2 계좌의 매도 판단 (2026-12-23 해기 "버전 2에서 파는 결정만 Claude 판단으로 … Opus 5.6로 고정 … 물길 정보를 전부 같은 형식으로 … 이유도 기록에") → public/trend/cz2_sell.json
#   사는 것(거르기·크기·더 사기)은 규칙 그대로. 손절선에 닿으면 파는 것과 손절선 올리기도 규칙 그대로. 그 밖의 매도(전부·절반·3분의 1)와 갈아타기 허락만 여기서 정함.
#   차례: acct_run.py --ask(체결·손절까지 해 본 모습을 cz2_ask.json에) → 이 파일(판단) → acct_run.py(판단대로 주문). 판단이 없는 날은 앱이 원래 파는 규칙으로 돎
#   3주 시험(맥의 bt_loop/three/run_sell.py)도 이 파일의 글과 형식을 그대로 씀. 웹 검색은 안 줌: 시험과 실전에서 보는 자료가 같아야 견줄 수 있음
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'public', 'trend')
MODEL = 'claude-opus-5-6'
EFFORT = 'high'
ACT = {'hold': '들고 감', 'third': '3분의 1 팔기', 'half': '절반 팔기', 'all': '전부 팔기'}
ST = {'new': '새로 생김', 'run': '흐르는 중', 'known': '다 아는 얘기', 'dry': '마름', 'unk': '아직 모름'}
TR = {'up': '차오름', 'flat': '그대로', 'down': '빠짐'}

SYSTEM = """당신은 가상 계좌 '크레이지2'에서 파는 결정만 맡습니다. 사는 것은 규칙이 합니다. 손절선에 닿으면 자동으로 팔리고, 손절선은 규칙이 올리기만 합니다. 당신은 지금 들고 있는 종목마다 오늘 종가를 보고 하나를 고릅니다. 판 것은 다음 장 시작가로 체결됩니다.
- hold: 들고 감 · third: 3분의 1 팔기 · half: 절반 팔기 · all: 전부 팔기

판단 순서
1. 물길이 지금까지 어떻게 흘러왔나: 그 종목이 걸린 물길과 갈래의 물 높이 기록, 50일선 위 종목 수(한 달 전→1주 전→지금), 큰 거래량 상승일과 하락일. 차오르는 중인지, 꼭대기에서 식는 중인지, 빠지는 중인지.
2. 앞으로 어떻게 흘러갈까: 물길의 이유가 아직 살아 있나, 적어 둔 '틀렸다면'이 실제로 일어났나, 막는 소식과 다가올 일정이 무엇을 바꾸나. 다른 물길로 돈이 옮겨 가는 모습이 있나. 모든 물길을 같이 보고 견준다.
3. 종목이 물길보다 센가 약한가: 산 뒤 움직임, 50일선, 거래량, 1년 고점과의 거리, 손절선까지 거리.
4. 미너비니의 눈: 잘 가는 종목은 충분히 달리게 둔다. 너무 빠르게 올라 꼭대기 모습(가장 큰 상승과 가장 큰 거래량)이 나오면 강할 때 일부를 판다. 큰 거래량으로 무너지거나 산 이유가 사라지면 손절선까지 기다리지 않고 판다. 괜찮은 수익을 손실로 바꾸지 않는다.

지킬 것
- 단지 올랐다는 이유나 시장이 무섭다는 이유만으로 팔지 않는다. 바라는 마음으로 들고 있지도 않는다. 대부분의 날은 할 일이 없는 것이 보통이다.
- '규칙이라면'은 원래 파는 규칙의 답이다. 참고만 하고, 다르게 정하면 왜 다른지 이유에 적는다.
- 넘겨받은 자료의 날짜 뒤에 무슨 일이 있었는지는 모른다. 자료에 없는 사실이나 숫자를 지어내지 않는다. 물길 자료가 없는 날은 없다고 적고 종목 자료로만 판단한다.
- 물길에 안 걸린 종목은 가장 가까운 물길을 억지로 붙이지 않는다.
- '갈아타기 제안'이 있으면 yes/no로 답한다. 새로 살 종목의 물길이 팔 종목보다 분명히 나을 때만 yes.

답은 아래 모양의 JSON 하나만 씁니다. 글은 쉬운 한국어 '~요'체, 칸마다 100자 안쪽.
```json
{"items":[{"s":"티커","act":"hold|third|half|all","past":"지금까지 물길이 어떻게 흘러왔나","next":"앞으로 어떻게 흘러갈 것 같나","why":"그래서 이렇게 정한 이유","wrong":"무엇을 보면 이 판단이 틀린 건가"}],"swap":{"ok":"yes|no","why":"이유"},"sum":"오늘 판단 한 줄"}
```
들고 있는 종목을 하나도 빠뜨리지 않습니다. 갈아타기 제안이 없으면 swap은 null."""


def _md(d):
    return f'{int(d[5:7])}/{int(d[8:10])}' if re.match(r'\d{4}-\d\d-\d\d', str(d)) else str(d)


def _hist(LV):
    """물길·갈래마다 물 높이 기록: 바뀐 날만 '12/02 1빠짐 → 12/05 3차오름'"""
    H = {}
    for x in LV or []:
        d = str(x.get('t') or '')[:10]
        for k, v in (x.get('lv') or {}).items():
            L = H.setdefault(k, [])
            if L and L[-1][0] == d:
                L.pop()
            if not L or L[-1][1:] != (v[0], v[1]):
                L.append((d, v[0], v[1]))
    return lambda k: ' → '.join(f'{_md(d)} {w}{TR.get(t, "")}' for d, w, t in H.get(k, [])[-10:]) or '없음'


def _num(o):
    if not o:
        return '가격 자료 없음'
    h = o.get('a50h') or []
    return f"{o.get('n')}종목 · 한 달 {o.get('r1m')}% · 50일선 위 {'→'.join(map(str, h)) or '모름'} · 큰 거래량 상승일 {o.get('acc')}·하락일 {o.get('dis')}"


def water(F, X, LV, STU, d):
    """물길 정보 전부를 날마다 같은 형식으로. 물길마다 같은 줄, 갈래마다 같은 줄"""
    if not F or not F.get('flows'):
        return '이 날은 아직 물길 지도가 없었어요.'
    H, P, last = _hist(LV), (X or {}).get('f') or {}, {}
    for x in STU or []:
        if x['id'] not in last or x['d'] >= last[x['id']]['d']:
            last[x['id']] = x
    news = lambda L, n: ' / '.join(f"{_md(x['d'])} {x.get('t')}" for x in sorted((y for y in L or [] if y.get('d')), key=lambda y: y['d'])[-n:]) or '없음'
    out = [f"가격 날짜: 미국 {(X or {}).get('us') or '없음'} · 한국 {(X or {}).get('kr') or '없음'}. 물 높이는 0(모름)~5(가장 높음)."]
    for f in F['flows']:
        p, s = P.get(f['id']) or {}, last.get(f['id']) or {}
        cal = [c for c in f.get('cal') or [] if str(c.get('d') or '')[:10] >= d]
        out += ['', f"## {f.get('k')} · {f.get('flow')}", f"상태: {ST.get(f.get('st'), f.get('st'))} · 물 높이 {f.get('pw')} · {TR.get(f.get('tr'), '모름')} · {_md(f['since']) if f.get('since') else '모름'}부터",
                f"물 높이 기록: {H(f['id'])}", f"숫자: {_num(p.get('all'))}", f"높이 근거: {f.get('pwn') or '없음'}", f"이유: {f.get('why') or '없음'}", f"틀렸다면: {f.get('wrong') or '없음'}",
                f"공부 결론: {_md(s['d']) + ' ' + str(s.get('verdict')) + ' · ' + str(s.get('sum') or '') if s else '없음'}", f"막는 소식: {news(f.get('dam'), 3)}", f"새 소식: {news(f.get('memo'), 3)}",
                f"다가올 일: {' / '.join(_md(c['d']) + ' ' + c['t'] for c in cal[:4] if len(str(c['d'])) >= 10) or '없음'}"]
        for b in f.get('br') or []:
            out.append(f"- 갈래 {b.get('n')} ({b.get('sub') or ''}) · {ST.get(b.get('st'), b.get('st'))} · 물 높이 {b.get('pw')} · {TR.get(b.get('tr'), '모름')} · 기록 {H(f['id'] + '|' + b.get('n', ''))} · {_num((p.get('br') or {}).get(b.get('n')))} · 회사 {', '.join(b.get('cos') or [])}")
    return '\n'.join(out)


def where(F, s):
    TK = (F or {}).get('tk') or {}
    return ', '.join(f"{f.get('k')}>{b.get('n')}" for f in (F or {}).get('flows') or [] for b in f.get('br') or [] if any((TK.get(c) or {}).get('s') == s for c in b.get('cos') or [])) or '지도에 없음'


def user(A, F, X, LV, STU):
    d = A['asof']
    L = [f"오늘은 {d} 미국 장이 끝난 뒤입니다. 시장: {A['mk']}. 계좌: 주식 {len(A['hold'])}종목 · 현금 {A['cash']}% · 시작부터 {A['ret']}%.", '', '# 모든 물길', water(F, X, LV, STU, d), '', '# 들고 있는 종목']
    for h in A['hold']:
        L += ['', f"## {h['s']}" + (f" {h['nm']}" if h.get('nm') else ''), f"물길: {where(F, h['s'])}", f"산 날 {h['date']} ({h['days']}거래일째) · 산 값 {h['cost']} · 지금 {h['px']} ({h['g']:+}%) · 비중 {h['w']}%",
              f"손절선 {h['stop']} (지금에서 {h['sd']}%) · 산 뒤 가장 높은 종가에서 {h['fromhi']}% · 1년 고점에서 {h['off']}%", f"50일선 {h['m50']}% · 200일선 {h['m200']}% (지금 값이 선보다 위면 +)",
              f"최근 25일 종가(거래량은 50일 평균의 배수): {h['bars']}", f"규칙이라면: {h['rule'] or '들고 감'}"]
    w = A.get('swap')
    L += ['', '# 갈아타기 제안', f"{w['sell']} 전부 팔고 {w['buy']} 사기 · {w['buy']}의 물길: {where(F, w['buy'])} · 산 이유: {w['why']}" if w else '없음']
    return '\n'.join(L)


def call(u):
    """Claude Code(구독)로 부름. 도구·설정·기억을 다 끄고 빈 폴더에서"""
    env = {k: v for k, v in os.environ.items() if k != 'ANTHROPIC_API_KEY' and not k.startswith('CLAUDE') or k == 'CLAUDE_CODE_OAUTH_TOKEN'}
    if env.get('CLAUDE_CODE_OAUTH_TOKEN'):
        env['CLAUDE_CODE_OAUTH_TOKEN'] = re.sub(r'\s+', '', env['CLAUDE_CODE_OAUTH_TOKEN'])
    exe = shutil.which('claude') or os.path.expanduser('~/.local/bin/claude')
    r = subprocess.run([exe, '-p', '--model', MODEL, '--effort', EFFORT, '--output-format', 'json', '--system-prompt', SYSTEM, '--tools', '', '--setting-sources', '', '--no-session-persistence'],
                       input=u, capture_output=True, text=True, timeout=1500, cwd=tempfile.mkdtemp(), env=env)
    o = json.loads(r.stdout) if r.stdout.strip().startswith('{') else {}
    if r.returncode or o.get('is_error') or not o.get('result'):
        raise RuntimeError(f"claude {r.returncode}: {str(o.get('result') or r.stderr or r.stdout)[-300:]}")
    used = sorted(o.get('modelUsage') or {})
    if used and not any(m.startswith(MODEL) for m in used):   # 고정한 모델이 아니면 그 판단은 안 씀
        raise RuntimeError(f'모델이 다름: {used}')
    return o['result'], used


def parse(t, A):
    m = re.findall(r'```json\s*(\{.*\})\s*```', t, re.S) or re.findall(r'(\{\s*"items".*\})', t, re.S)
    R, cl = json.loads(m[-1]), lambda v, n=200: str(v or '').strip()[:n]
    I = {}
    for x in R.get('items') or []:
        if x.get('s') in {h['s'] for h in A['hold']} and x.get('act') in ACT:
            I[x['s']] = dict(act=x['act'], **{k: cl(x.get(k)) for k in ('past', 'next', 'why', 'wrong')})
    miss = [h['s'] for h in A['hold'] if h['s'] not in I]
    if miss:
        raise RuntimeError(f'빠진 종목 {miss}')
    w = A.get('swap')
    sw = dict(sell=w['sell'], buy=w['buy'], ok=(R.get('swap') or {}).get('ok') == 'yes', why=cl((R.get('swap') or {}).get('why'))) if w else None
    return dict(asof=A['asof'], model=MODEL, sum=cl(R.get('sum')), items=I, swap=sw, rule={h['s']: h['rule'] for h in A['hold'] if h['rule']})


def judge(A, F, X, LV, STU):
    u, e = user(A, F, X, LV, STU), None
    for _ in range(2):
        try:
            t, used = call(u)
            return parse(t, A), u, used
        except Exception as x:
            e = x
            print('매도 판단 다시 시도:', str(x)[:300])
    raise e


def main():
    rj = lambda f, z=None: json.load(open(os.path.join(OUT, f), encoding='utf-8')) if os.path.exists(os.path.join(OUT, f)) else z
    A, old = rj('cz2_ask.json'), rj('cz2_sell.json', {}) or {}
    if not A or not A.get('hold'):
        return print('매도 판단: 물어볼 종목 없음')
    if old.get('asof') == A['asof']:
        return print('매도 판단: 이미 있음', A['asof'])   # 지난 판단은 안 고침
    J, u, used = judge(A, rj('flows.json'), rj('flows_px.json'), rj('flows_lvlog.json'), rj('flows_study.json'))
    J['t'] = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).replace(microsecond=0).isoformat()
    J['log'] = ((old.get('log') or []) + ([{k: v for k, v in old.items() if k != 'log'}] if old.get('items') else []))[-90:]
    json.dump(J, open(os.path.join(OUT, 'cz2_sell.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('매도 판단', J['asof'], used, {s: v['act'] for s, v in J['items'].items()}, '·', J['sum'], '· 넘긴 글', len(u), '자')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('매도 판단 실패 (오늘은 원래 파는 규칙으로):', str(e)[:300])
        sys.exit(1)
