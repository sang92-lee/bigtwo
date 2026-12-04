# 돈길 물 높이 아침 판단 (GitHub Actions, 스캔·flows_px.py 바로 뒤, 종목 판단 전): 지도에 있는 돈길·갈래마다
# 물 높이(pw 0~5)와 방향(tr up/flat/down)을 그날 종가 숫자로 Claude가 다시 정해 public/trend/flows.json에 쓴다.
# - 바꾸는 것: 있는 돈길·갈래의 pw·tr·pwn(근거 한 줄)과 파일의 asof·pwnote·lv뿐. 돈길 이름·갈래·상태(st)·회사·새 돈길은 안 건드림
#   (그건 글을 읽어야 해서 맥 아침 작업이나 해기 요청 때 Claude가 함)
# - 숫자가 없는 돈길·갈래(종목 0개)는 그대로 둠. 같은 종가로 이미 봤으면 건너뜀(FLOW_FORCE=1이면 다시)
# - 결정은 flows_run.json에도 남김 → 커밋 때 다른 곳에서 flows.json을 먼저 고쳤으면 그 위에 다시 얹음(--reapply)
# - 하루치 물 높이는 flows_lvlog.json에 쌓음(나중에 물 높이가 맞았나 채점용)
import json, os, re, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'public', 'trend')
KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST).replace(microsecond=0)
P_FL, P_RUN, P_LOG = (os.path.join(OUT, f) for f in ('flows.json', 'flows_run.json', 'flows_lvlog.json'))
SCALE = ['아직 모름', '얕음', '고이는 중', '흐름이 보임', '세게 흐름', '넘치는 중']
TRS = {'up': '세지는 중', 'flat': '제자리', 'down': '빠지는 중'}


def rd(p, d=None):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return d


def wr(p, o):
    json.dump(o, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


def status(ok, how, msg, n=0, d=None, ch=None, sm=''):
    try: wr(P_RUN, dict(t=NOW.isoformat(), ok=bool(ok), how=how, n=n, msg=str(msg)[:300], d=d, sum=sm, ch=ch or {}))
    except Exception as e: print('status fail', e)


def md(d):
    try: return f'{int(d[5:7])}/{int(d[8:10])}'
    except Exception: return d or ''


def apply(F, ch, d, sm, add=False):
    """결정(ch: {'id' 또는 'id|갈래': [pw, tr, pwn]})을 flows.json에 얹는다. 없는 돈길·갈래는 무시. 바뀐 개수를 돌려줌"""
    n = 0
    for f in F.get('flows', []):
        for key, o in [(f['id'], f)] + [(f['id'] + '|' + b['n'], b) for b in f.get('br', [])]:
            v = ch.get(key)
            if not v: continue
            pw, tr, pwn = v
            if (o.get('pw'), o.get('tr')) != (pw, tr): n += 1
            o['pw'], o['tr'] = pw, tr
            if pwn: o['pwn'] = pwn
    F['asof'] = NOW.date().isoformat()
    if add: F.setdefault('lv', {})['add'] = dict(t=NOW.isoformat(), n=n, sum=sm); return n   # 같은 종가에 새로 넣은 돈길·갈래만 채운 때: 아침 판단 기록은 그대로
    F['lv'] = dict(d=d, t=NOW.isoformat(), n=n, sum=sm)
    F['pwnote'] = ('물 높이는 Claude가 매일 아침 그날 숫자로 다시 정해요. 그 돈길 종목들의 한 달·석 달 수익, 50·200일선 위에 있는지, '
                   f'큰 거래량으로 오른 날과 내린 날을 봐요 ({md(d)} 종가).')
    return n


if '--reapply' in sys.argv:
    # 커밋 직전 충돌 때: 다른 곳에서 고친 flows.json(이미 작업 폴더에 있음) 위에 오늘 결정만 다시 얹는다
    R = rd(P_RUN, {}); F = rd(P_FL)
    if not (R.get('ok') and R.get('ch') and F): print('reapply: 얹을 결정 없음'); sys.exit(0)
    print('reapply', apply(F, {k: tuple(v) for k, v in R['ch'].items()}, R.get('d'), R.get('sum', ''), add=bool(R.get('add')))); wr(P_FL, F); sys.exit(0)

TOKEN = os.environ.get('CLAUDE_CODE_OAUTH_TOKEN', '').strip()
LOCAL = os.environ.get('JUDGE_LOCAL') == '1'
if not (TOKEN or LOCAL): print('flow_judge: 토큰 없음 → 건너뜀'); status(False, 'none', '토큰 없음'); sys.exit(0)
F = rd(P_FL); PX = rd(os.path.join(OUT, 'flows_px.json'), {}) or {}
if not F or not PX.get('t'): print('flow_judge: 자료 없음'); status(False, 'skip', 'flows.json 또는 flows_px.json 없음'); sys.exit(0)
D = f"{PX.get('us')}/{PX.get('kr')}"   # 이번 숫자가 어느 종가인지 (미국/한국)
# 같은 종가로 이미 봤으면, 그 뒤 새로 넣은 돈길·갈래(물 높이 0, 숫자 있음)만 채운다 (FLOW_FORCE=1이면 전부 다시)
ADD = (F.get('lv') or {}).get('d') == D and os.environ.get('FLOW_FORCE') != '1'

# 1) 돈길·갈래마다 숫자 묶기 (flows_px.json의 종목 숫자를 지도에 걸린 회사로 모음)
TK = F.get('tk', {}); T = PX['t']
def med(a):
    a = sorted(a); n = len(a)
    return None if not n else round(a[n // 2] if n % 2 else (a[n // 2 - 1] + a[n // 2]) / 2, 1)
def stats(names):
    xs = [T[TK[c]['s']] for c in dict.fromkeys(names) if c in TK and TK[c]['s'] in T]
    if not xs: return None
    cnt = lambda k: sum(x.get('st') == k for x in xs)
    return dict(n=len(xs), r1m=med([x['r1m'] for x in xs]), r3m=med([x['r3m'] for x in xs]), off=med([x['off'] for x in xs]),
                a50=sum(bool(x.get('a50')) for x in xs), a200=sum(bool(x.get('a200')) for x in xs),
                ride=cnt('ride'), turn=cnt('turn'), wait=cnt('wait'), out=cnt('out'), acc=sum(x.get('acc') or 0 for x in xs), dis=sum(x.get('dis') or 0 for x in xs),
                a50h=[sum(bool((x.get('h50') or [0, 0, 0])[i]) for x in xs) for i in range(3)])
def line(key, name, o, s):
    return (f"- {key} | {name} | 상태 {o.get('st')} | 지금 물 높이 {o.get('pw', 0)}({SCALE[min(max(int(o.get('pw') or 0), 0), 5)]}), 방향 {o.get('tr', 'flat')} | 근거였던 말: {(o.get('pwn') or '')[:70]}\n"
            f"  숫자: 종목 {s['n']}개, 한 달 {s['r1m']:+}%, 석 달 {s['r3m']:+}%, 1년 고점에서 {s['off']}%, 50일선 위 {s['a50']}개(같은 종목이 한 달 전 {s['a50h'][0]}개·1주 전 {s['a50h'][1]}개), 200일선 위 {s['a200']}개, "
            f"타는 중 {s['ride']}·돌아서는 중 {s['turn']}·기다림 {s['wait']}·빠지는 중 {s['out']}, 큰 거래량 상승일 {s['acc']}·하락일 {s['dis']}")
rows, keys = [], {}
for f in F['flows']:
    s = stats(f.get('big', []) + [c for b in f.get('br', []) for c in b.get('cos', [])])
    if s and ADD and int(f.get('pw') or 0) > 0: s = None
    if s: rows.append(line(f['id'], f"{f.get('k')} · {f.get('flow')}", f, s)); keys[f['id']] = f
    for b in f.get('br', []):
        s = stats(b.get('cos', []))
        if s and ADD and int(b.get('pw') or 0) > 0: s = None
        if s: k = f['id'] + '|' + b['n']; rows.append(line(k, f"{f.get('k')} › {b['n']}", b, s)); keys[k] = b
if not rows and ADD: print('flow_judge: 이 종가로 이미 봄', D); status(True, 'skip', f'{D} 종가로 이미 봤어요', d=D); sys.exit(0)
if not rows: print('flow_judge: 숫자 있는 돈길 없음'); status(False, 'skip', '숫자 있는 돈길 없음', d=D); sys.exit(0)

# 시장 바탕 (물 높이는 시장보다 센가로 봄)
AG = rd(os.path.join(OUT, 'agrade.json'), {}) or {}; KM = PX.get('krmk') or {}
allx = list(T.values())
mkt = (f"미국 시장 판단: {(AG.get('mk') or {}).get('sit', '모름')}. 한국: 코스피 1년 고점에서 {(KM.get('ks') or {}).get('off')}%, "
       f"50일선 {'위' if (KM.get('ks') or {}).get('a50') else '아래'}, 200일선 {'위' if (KM.get('ks') or {}).get('a200') else '아래'}"
       f" / 코스닥 1년 고점에서 {(KM.get('kq') or {}).get('off')}% (한국 시장 톤 {KM.get('tone', '모름')}). "
       f"지도에 걸린 종목 전체 {len(allx)}개의 한 달 가운데 값 {med([x['r1m'] for x in allx])}%, 석 달 {med([x['r3m'] for x in allx])}%.")

SYSTEM = """너는 마크 미너비니 방식으로 공부하는 해기의 앱 '불기둥 챔피언'의 돈길 지도에서, 돈길과 갈래마다 '물 높이'와 '방향'을 그날 종가 숫자로 다시 정한다.
돈길 = 돈이 몰려 흐르는 산업 이야기. 물 높이 = 그 돈길 종목들로 지금 돈이 얼마나 세게 흐르나. 이야기가 맞는지는 판단하지 않는다(그건 따로 함). 숫자만 본다.

물 높이 (0~5):
0 아직 모름(숫자로 판단할 수 없음) · 1 얕음(대부분 50일선 아래, 한 달·석 달 마이너스, 하락일이 많음) · 2 고이는 중(바닥을 다지거나 섞임) ·
3 흐름이 보임(절반 넘게 50일선 위, 한 달 플러스, 상승일이 하락일과 비슷하거나 많음) · 4 세게 흐름(대부분 50·200일선 위, 시장보다 확실히 셈, 상승일이 많음) ·
5 넘치는 중(석 달에 크게 오르고 고점 근처, 상승일이 아주 많음 — 늦게 타면 위험)
방향: up 세지는 중 / flat 제자리 / down 빠지는 중 — 같은 종목의 50일선 위 개수가 1주 전·한 달 전보다 늘었는지(물이 느는지)를 먼저 보고, 한 달 흐름이 석 달 흐름보다 나아지는지, 큰 거래량 상승일과 하락일, 타는 중·빠지는 중 개수로 본다.

규칙:
- 시장과 견준다(시장 전체가 빠질 때 덜 빠지고 먼저 버티는 돈길이 강함). 미너비니가 보는 건 시장보다 강한 주식이 몰려 있는 곳이다.
- 하루에 한 칸 넘게 바꾸려면 숫자로 분명한 이유가 있어야 한다(예: 절반이 50일선 아래로 빠짐). 숫자가 그대로면 그대로 둔다.
- 종목이 1~2개뿐인 갈래는 조심스럽게(0~3 안에서).
- 근거(pwn)는 해기가 바로 알아듣게 쉬운 한국어 "~요"체 한두 문장, 숫자 한두 개를 넣어 80자 안. 영어 약어 쓰지 않는다.
- 사라·팔라는 말은 하지 않는다. 연습용 공부 지도다.

답은 마지막에 ```json 블록 하나만:
{"sum": "오늘 크게 바뀐 곳 한 줄", "lv": {"<키>": {"pw": 0~5 정수, "tr": "up|flat|down", "pwn": "근거"}}}
<키>는 받은 목록의 키를 그대로 쓰고, 받은 키 전부에 답한다."""
USER = f"오늘 숫자 ({D} 종가, 미국/한국)\n시장: {mkt}\n\n돈길·갈래 목록 (키 | 이름 | 지금 값 | 숫자):\n" + "\n".join(rows)


def via_cli():
    import subprocess, tempfile, shutil
    exe = shutil.which('claude') or os.path.expanduser('~/.local/bin/claude')
    env = {k: v for k, v in os.environ.items() if k != 'ANTHROPIC_API_KEY'}
    if TOKEN: env['CLAUDE_CODE_OAUTH_TOKEN'] = re.sub(r'\s+', '', TOKEN)
    try:
        r = subprocess.run([exe, '-p', '--model', 'claude-opus-5-5', '--effort', 'max', '--output-format', 'json', '--system-prompt', SYSTEM,
                            '--permission-mode', 'dontAsk', '--no-session-persistence'], input=USER, capture_output=True, text=True, timeout=1500, cwd=tempfile.mkdtemp(), env=env)
    except Exception as e: status(False, 'cli', '못 돌림: ' + repr(e)[:280], d=D); print('flow_judge: CLI 못 돌림', repr(e)[:300]); sys.exit(0)
    if r.returncode != 0: m = (r.stderr or r.stdout)[-600:]; status(False, 'cli', f'실패 {r.returncode}: ' + m[-280:], d=D); print('flow_judge: CLI 실패', m); sys.exit(0)
    o = json.loads(r.stdout)
    if o.get('is_error'): status(False, 'cli', '오류: ' + str(o.get('result'))[:280], d=D); print('flow_judge: 오류', str(o.get('result'))[:400]); sys.exit(0)
    return o.get('result') or ''


if os.environ.get('FLOW_DRY') == '1': print(SYSTEM[:300], '\n...\n', USER); sys.exit(0)
text = open(os.environ['FLOW_FAKE'], encoding='utf-8').read() if os.environ.get('FLOW_FAKE') else via_cli()   # FLOW_FAKE: 맥에서 시험할 때 가짜 답
m = re.findall(r'```json\s*(\{.*?\})\s*```', text, re.S) or re.findall(r'(\{\s*"sum".*\})', text, re.S)
try: R = json.loads(m[-1])
except Exception as e: status(False, 'cli', f'답을 못 읽음: {e}', d=D); print('flow_judge: JSON 못 읽음', text[-600:]); sys.exit(0)

# 2) 확인 뒤 얹기: 받은 키만, 값 범위 확인. 하루 두 칸 넘는 변화는 두 칸까지로 자름(근거는 남김)
ch = {}
for k, v in (R.get('lv') or {}).items():
    o = keys.get(k)
    if o is None or not isinstance(v, dict): continue
    try: pw = int(v.get('pw'))
    except Exception: continue
    tr = v.get('tr') if v.get('tr') in TRS else (o.get('tr') or 'flat')
    p0 = int(o.get('pw') or 0); pw = min(max(pw, 0), 5)
    if p0 > 0: pw = min(max(pw, p0 - 2), p0 + 2)
    ch[k] = (pw, tr, re.sub(r'\s+', ' ', str(v.get('pwn') or ''))[:120])
if not ch: status(False, 'cli', '쓸 수 있는 답이 없음', d=D); print('flow_judge: 쓸 답 없음', text[-400:]); sys.exit(0)
sm = re.sub(r'\s+', ' ', str(R.get('sum') or ''))[:160]
before = {k: (int(o.get('pw') or 0), o.get('tr')) for k, o in keys.items()}
n = apply(F, ch, D, sm, add=ADD); wr(P_FL, F)
status(True, 'Claude Code·Max 구독', ('새로 넣은 ' if ADD else '') + f'돈길·갈래 {len(ch)}곳 봄, {n}곳 바뀜', n=n, d=D, ch=ch, sm=sm)
if ADD:
    try: R0 = rd(P_RUN, {}); R0['add'] = True; wr(P_RUN, R0)
    except Exception: pass
LG = rd(P_LOG, []) or []
LG.append(dict(d=D, t=NOW.isoformat(), sum=sm, lv={k: [v[0], v[1]] for k, v in ch.items()}))
wr(P_LOG, LG[-400:])
print('flow_judge:', len(ch), '곳 봄,', n, '곳 바뀜 ·', sm)
for k, v in ch.items():
    if before.get(k) != (v[0], v[1]): print('  ', k, before.get(k), '→', v[:2], v[2][:60])
