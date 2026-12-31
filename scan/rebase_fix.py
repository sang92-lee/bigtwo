# 스캔·판단 결과를 올릴 때, 다른 곳(맥 아침 작업·해기 요청 때의 Claude)이 같은 파일을 먼저 올려서 git pull --rebase가 부딪히면 푼다.
# - public/trend/flows.json: 먼저 올라간 지도(물길·갈래를 고쳤을 수 있음)를 받고, 이번 실행이 넣은 물길·갈래(flow_make.py --reapply)·공부 결과(flow_study.py --reapply)·새로 찾은 회사(flow_fill.py --reapply)·물 높이(flow_judge.py --reapply)만 다시 얹음
# - flows_lvlog.json·flows_cand.json·flows_study.json(목록)은 두 쪽을 합치고, flows_seen.json(블로그별 읽은 글)도 합침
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
    # 고르기(claude_pick.py, 12/10): 고른 순서는 나중에 적힌 쪽, 지난 순서 기록은 합침
    pa, pb = a.get('pick') or {}, b.get('pick') or {}
    if pa or pb: o['pick'] = pb if str(pb.get('t') or '') > str(pa.get('t') or '') else pa
    hs = {str(e.get('t')): e for e in (a.get('picks') or []) + (b.get('picks') or [])}
    if hs: o['picks'] = [hs[k] for k in sorted(hs)][-120:]
    o['asof'] = max(str(a.get('asof') or ''), str(b.get('asof') or ''))
    return o


U = [p for p in git('diff', '--name-only', '--diff-filter=U').stdout.split() if p]
MINE = set(git('show', '--name-only', '--format=', 'REBASE_HEAD').stdout.split())   # 지금 얹는 커밋(이번 실행)이 바꾼 파일
if not U: print('rebase_fix: 부딪힌 파일이 없음 (다른 이유로 실패)'); git('rebase', '--abort'); sys.exit(1)
U.sort(key=lambda p: p.endswith('public/trend/flows.json'))   # 지도는 맨 끝에: 다시 얹을 때 읽는 결과 파일들이 먼저 정리돼 있어야 함
for p in U:
    if p.endswith('public/trend/flows.json'):
        git('checkout', '--ours', p)   # 리베이스 중 --ours = 먼저 올라간 쪽
        for sc, rf in (('flow_make.py', 'public/trend/flows_make_run.json'), ('flow_study.py', 'public/trend/flows_study_run.json'), ('flow_fill.py', 'public/trend/flows_fill_run.json'), ('flow_judge.py', 'public/trend/flows_run.json')):
            if rf not in MINE: print('rebase_fix: 이번 실행은', sc, '결과가 없음 → 안 얹음'); continue   # 다른 실행이 낸 결과(이미 지도에 있거나 일부러 뺀 것)는 건드리지 않음
            r = subprocess.run([sys.executable, os.path.join(HERE, sc), '--reapply'])
            print('rebase_fix: flows.json ←', sc, '다시 얹기', r.returncode)
    elif p.endswith('public/trend/flows_lvlog.json') or p.endswith('public/trend/flows_cand.json') or p.endswith('public/trend/flows_study.json'):
        try:
            a = json.loads(git('show', ':2:' + p).stdout or '[]'); b = json.loads(git('show', ':3:' + p).stdout or '[]')
            seen, out = set(), []
            for e in a + b:
                k = json.dumps(e, sort_keys=True, ensure_ascii=False)
                if k not in seen: seen.add(k); out.append(e)
            json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('rebase_fix:', p, '두 쪽 합침')
        except Exception as e: print('rebase_fix:', p, '합치기 실패 → 이번 것', e); git('checkout', '--theirs', p)
    elif p.endswith('public/trend/flows_seen.json'):
        try:
            a = json.loads(git('show', ':2:' + p).stdout or '{}'); b = json.loads(git('show', ':3:' + p).stdout or '{}')
            for k, v in b.items(): a[k] = list(dict.fromkeys((a.get(k) or []) + v))[-200:]
            json.dump(a, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('rebase_fix: flows_seen.json 합침')
        except Exception as e: print('rebase_fix: flows_seen 합치기 실패 → 이번 것', e); git('checkout', '--theirs', p)
    elif p.endswith('public/trend/flows_fill.json'):   # 회사 채우기 장부: 종목마다 나중에 본 쪽, 날짜 기록은 합침
        try:
            a = json.loads(git('show', ':2:' + p).stdout or '{}'); b = json.loads(git('show', ':3:' + p).stdout or '{}'); lg = {e[0]: e for e in (a.pop('_log', None) or []) + (b.pop('_log', None) or [])}
            for k, v in b.items():
                if str(v.get('d') or '') >= str((a.get(k) or {}).get('d') or ''): a[k] = v
            a['_log'] = [lg[d] for d in sorted(lg)]
            json.dump(a, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('rebase_fix: flows_fill.json 합침')
        except Exception as e: print('rebase_fix: flows_fill 합치기 실패 → 이번 것', e); git('checkout', '--theirs', p)
    elif p.endswith(('public/trend/claude.json', 'public/trend/claude_ch.json')):   # 도전자 판단 파일도 같은 꼴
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
