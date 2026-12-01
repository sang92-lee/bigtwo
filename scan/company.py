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
def attach(rows, SQ):
    for x in rows: judge(x, SQ.get(x['s'])); x['co'] = x['cg'] == 'A'
    return sum(x['cg'] == 'A' for x in rows), sum(x['cg'] == 'B' for x in rows)
