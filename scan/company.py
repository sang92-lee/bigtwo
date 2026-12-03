# S2 회사 판정 (미너비니 순서: 이익이 먼저, 매출은 그 이익이 진짜인지 확인) — 2026-12-01, v4 첫 단계
# 출처(MINERVINI_PRINCIPLES.md '펀더멘털'): 분기 이익 성장 되도록 +25~30%↑, 가속, 매출이 받쳐 줌, 일회성 아닌 이익. 지난 실적만이 아니라 앞으로의 전망.
# cg: 'A' 살 후보(다 맞음) / 'B' 지켜봄(이익 +25%↑인데 모자란 게 있음) / 'L' 차트 대장(실적은 약한데 RS 95↑) / 'C' 안 삼.
# 2026-12-01 넓힘: 백테스트(v4/q1_focus)에서 목록을 좁힐수록 대박주를 놓침 → 가능성은 넓게 펼치고 고르기·플레이는 사람이. cw: 이유 한 줄. eh·rh: 최근 4분기 이익·매출 성장(%), 작년 같은 분기 대비.
from datetime import date
def yoy(rows):
    by = {r[0]: r for r in rows}; ends = sorted(by); out = []
    for i, e in enumerate(ends):
        de = date.fromisoformat(e); pe = [x for x in ends[:i] if 350 <= (de - date.fromisoformat(x)).days <= 380]
        if not pe: continue
        v, pv = by[e][2], by[pe[-1]][2]
        out.append((int(round(max(-9.99, min(9.99, v/pv - 1))*100)), True) if pv > 0 else ((100 if v > 0 else -100), False))   # (성장 %, 작년에 흑자였나)
    return out[-4:]
def judge(x, q):
    """x: 후보 한 줄(rs, fw, nqr, nye …), q: {'eps': rows, 'rev': rows} 또는 None"""
    e = yoy(q['eps']) if q and q.get('eps') else []; r = yoy(q['rev']) if q and q.get('rev') else []
    x['eh'] = [v for v, _ in e]; x['rh'] = [v for v, _ in r]
    x['ehr'] = [bool(t) for _, t in e]   # 그 분기 %가 진짜인가 (작년이 적자면 False: eh의 +100은 흑자 전환, -100은 적자) — 앱 글자용, 판정엔 안 씀
    lead = x.get('rs', 0) >= 95
    if not e: x['cg'], x['cw'] = ('L' if lead else 'C'), '이익 자료 없음' + (' · RS %d 차트 힘' % x['rs'] if lead else ''); return x
    e0, real0 = e[-1]; e1 = e[-2][0] if len(e) > 1 else None; r0 = r[-1][0] if r else None
    no = []                                                     # 안 사는 이유
    if e0 < 25: no.append(f'이익 성장 {e0:+d}% (기준 +25%)')
    if x.get('fw') == 'bad': no.append('전망 꺾임')
    if no: x['cg'], x['cw'] = ('L' if lead and x.get('fw') != 'bad' else 'C'), ' · '.join(no) + (' · RS %d 차트 힘' % x['rs'] if lead and x.get('fw') != 'bad' else ''); return x
    lack = []                                                   # 하나가 모자라 지켜만 보는 이유
    if not real0 or e0 >= 300: lack.append('작년 이익이 적자·아주 작아서 %만 큼(일회성일 수 있음)')
    if e1 is not None and not (e0 > e1 or e1 >= 25): lack.append(f'이익 성장이 이어지지 않음({e1:+d}% → {e0:+d}%)')
    if r0 is None: lack.append('매출 자료 없음')
    elif r0 < 10: lack.append(f'매출이 안 받쳐 줌({r0:+d}%)')
    if x.get('nye') is not None and x['nye'] < 10: lack.append(f"내년 이익 전망 {x['nye']:+d}%")
    if x.get('rs', 0) < 85: lack.append(f"RS {x.get('rs')}(대장주는 85↑)")
    if lack: x['cg'], x['cw'], x['nl'] = 'B', ' · '.join(lack), len(lack); return x   # 이익 +25%↑이면 모자란 게 있어도 지켜봄(모자란 개수 nl)
    acc = e1 is not None and e0 > e1
    x['cg'], x['cw'] = 'A', f"이익 {e0:+d}%{'(가속)' if acc else ''} · 매출 {r0:+d}%가 받쳐 줌" + (f" · 내년 이익 전망 {x['nye']:+d}%" if x.get('nye') is not None else '')
    return x
# 유형별 판정 (책 1권의 여섯 유형 → 자료로 가르는 다섯). 2026-12-02, 연구실 v4/types.py · 채점 v4/q6 (그가 2021년에 산 20건: 한 가지 기준 13건 → 유형별 17건)
# ty: lead 주도주(위 judge 그대로) / inst 기관 선호주 / cyc 경기순환주 / turn 턴어라운드 / ipo 새내기주. 스캔이 ty0(inst·cyc·ipo)와 iok(유형 기준 통과)·it(좁게 모임)를 붙여 줌
TYN = dict(lead='주도주', inst='기관 선호주', cyc='경기순환주', turn='턴어라운드', ipo='새내기주')
def judge_ty(x, q):
    judge(x, q); t0 = x.get('ty0'); e = yoy(q['eps']) if q and q.get('eps') else []; r = yoy(q['rev']) if q and q.get('rev') else []
    e0, real0 = e[-1] if e else (None, True); e1 = e[-2][0] if len(e) > 1 else None; r0 = r[-1][0] if r else None; rs = x.get('rs', 0); bad = x.get('fw') == 'bad'
    es = '이익 자료 없음' if e0 is None else f'이익 {e0:+d}%'
    if t0 == 'ipo':                                      # 새내기주: 1년 기준을 못 재니 50일선 위·상장 뒤 고점 25% 안이면 올림. 매출이 빠르게 늘면 A
        x['ty'] = 'ipo'
        if not x.get('iok') or bad: x['cg'], x['cw'] = 'C', ('전망 꺾임' if bad else '50일선 아래이거나 상장 뒤 고점에서 멀어요'); return x
        # 지켜봄까지만(A를 주지 않음): 그가 2021년에 거래한 새내기주와 아닌 새내기주를 이 기준이 1.4배밖에 못 가름(연구실 v4/q10)
        x['cg'], x['cw'], x['nl'] = 'B', '상장 1년 안 · 50일선 위 · ' + ('매출 자료 없음' if r0 is None else f'매출 {r0:+d}%'), (0 if r0 is not None and r0 >= 25 else 1)
        return x
    if t0 == 'inst':                                     # 기관 선호주: RS·이익 성장률을 안 봄. 긴 추세가 살아 있고 50일선을 되찾았나, 좁게 모였나
        x['ty'] = 'inst'
        if x.get('cg') == 'A': return x
        if not x.get('iok') or bad: x['cg'], x['cw'] = 'C', ('전망 꺾임' if bad else '200일선·50일선 아래이거나 고점에서 멀어요'); return x
        # 지켜봄까지만(A를 주지 않음, 주도주 기준으로 A인 대형주는 위에서 그대로 A): 이 기준은 그가 거래한 대형주와 아닌 대형주를 못 가름(1.0배, 연구실 v4/q10)
        x['cg'], x['cw'], x['nl'] = 'B', ('대형주 · 200일선 위 · 50일선이 돌아섬 · 최근 10일이 좁음' if x.get('it') else '대형주 · 200일선·50일선 위 · 아직 좁게 모이지 않음') + f' · {es} · RS {rs}', (0 if x.get('it') else 1)
        return x
    if t0 == 'cyc' and e0 is not None and e0 >= 25 and not bad:   # 경기순환주: 작년 적자·아주 큰 % 를 흠으로 안 봄(업황이 돌아설 때 원래 그럼)
        x['ty'] = 'cyc'; lack = []
        if r0 is None or r0 < 10: lack.append('매출 자료 없음' if r0 is None else f'매출이 안 받쳐 줌({r0:+d}%)')
        if rs < 85: lack.append(f'RS {rs}(85↑)')
        if lack: x['cg'], x['cw'], x['nl'] = 'B', f'업황이 돌아섬 · {es} · ' + ' · '.join(lack), len(lack)
        else: x['cg'], x['cw'] = 'A', f'업황이 돌아섬 · {es} · 매출 {r0:+d}%'
        return x
    if e0 is not None and not bad and ((not real0 and e0 > 0) or e0 >= 100):   # 턴어라운드: 적자에서 흑자로, 또는 이익이 두 배 넘게. 최근 두 분기가 다 좋아야 A
        x['ty'] = 'turn'; lack = []
        if e1 is None or e1 < 25: lack.append('전 분기는 아직 약함' + ('' if e1 is None else f'({e1:+d}%)'))
        if r0 is None or r0 < 10: lack.append('매출 자료 없음' if r0 is None else f'매출이 안 받쳐 줌({r0:+d}%)')
        if rs < 85: lack.append(f'RS {rs}(85↑)')
        if x.get('nye') is not None and x['nye'] < 10: lack.append(f"내년 이익 전망 {x['nye']:+d}%")
        if lack: x['cg'], x['cw'], x['nl'] = 'B', ('적자에서 흑자로' if not real0 else f'이익 {e0:+d}%') + ' · ' + ' · '.join(lack), len(lack)
        else: x['cg'], x['cw'] = 'A', ('적자에서 흑자로' if not real0 else f'이익 {e0:+d}%') + f' · 전 분기 {e1:+d}% · 매출 {r0:+d}%'
        return x
    x['ty'] = 'cyc' if t0 == 'cyc' else 'lead'; return x
def attach(rows, SQ):
    for x in rows: judge_ty(x, SQ.get(x['s'])); x['co'] = x['cg'] == 'A'
    return sum(x['cg'] == 'A' for x in rows), sum(x['cg'] == 'B' for x in rows)
