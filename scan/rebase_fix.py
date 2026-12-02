# 스캔·판단 결과를 올릴 때, 다른 곳(맥 아침 작업·해기 요청 때의 Claude)이 같은 파일을 먼저 올려서 git pull --rebase가 부딪히면 푼다.
# - public/trend/flows.json: 먼저 올라간 지도(물길·갈래를 고쳤을 수 있음)를 받고, 오늘 물 높이 결정만 다시 얹음 (flow_judge.py --reapply)
# - public/trend/claude.json: 두 쪽 판단을 합침 (같은 종목이 같은 칸에 있으면 t가 나중인 것, log는 합침)
# - 그 밖의 파일(스캔 결과): 이번 실행 것을 씀
# 쓰는 법: git pull --rebase || python scan/rebase_fix.py
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True)


def merge_cj(a, b):
    o = dict(a)
    for side in ('yes', 'no'):
        m = dict(a.get(side) or {})
        for k, v in (b.get(side) or {}).items():
            if k not in m or str(v.get('t') or '') > str(m[k].get('t') or ''): m[k] = v
        o[side] = m
    seen, lg = set(), []
    for e in (a.get('log') or []) + (b.get('log') or []):
        s = json.dumps(e, sort_keys=True, ensure_ascii=False)
        if s not in seen: seen.add(s); lg.append(e)
    o['log'] = lg
    o['asof'] = max(str(a.get('asof') or ''), str(b.get('asof') or ''))
    return o


U = [p for p in git('diff', '--name-only', '--diff-filter=U').stdout.split() if p]
if not U: print('rebase_fix: 부딪힌 파일이 없음 (다른 이유로 실패)'); git('rebase', '--abort'); sys.exit(1)
for p in U:
    if p.endswith('public/trend/flows.json'):
        git('checkout', '--ours', p)   # 리베이스 중 --ours = 먼저 올라간 쪽
        r = subprocess.run([sys.executable, os.path.join(HERE, 'flow_judge.py'), '--reapply'])
        print('rebase_fix: flows.json ← 먼저 올라간 지도 + 오늘 물 높이', r.returncode)
    elif p.endswith('public/trend/claude.json'):
        try:
            a = json.loads(git('show', ':2:' + p).stdout); b = json.loads(git('show', ':3:' + p).stdout)
            json.dump(merge_cj(a, b), open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
            print('rebase_fix: claude.json 두 쪽 판단 합침')
        except Exception as e:
            print('rebase_fix: claude.json 합치기 실패 → 이번 실행 것', e); git('checkout', '--theirs', p)
    else:
        git('checkout', '--theirs', p); print('rebase_fix:', p, '← 이번 실행 것')
    git('add', p)
r = subprocess.run(['git', '-c', 'core.editor=true', 'rebase', '--continue'])
if r.returncode: print('rebase_fix: 이어 가기 실패'); git('rebase', '--abort'); sys.exit(1)
print('rebase_fix: 풀었음')
