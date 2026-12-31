# 물길 지도(public/trend/flows.json)에 걸린 미국·한국 종목의 가격과 수급을 매일 받아 flows_px.json으로 쓴다.
# 물길 이름·갈래·강도 판단은 사람이(Claude가 글을 읽고) 정하고, 이 파일은 숫자만 갱신한다.
# 상태: ride 물길 타는 중(50일선·200일선 위 + 한 달 오름 + 큰 거래량 상승일 ≥ 하락일) / turn 돌아서는 중(50일선 위 + 한 달 오름) / out 빠지는 중(50일선 아래 + 한 달 내림) / wait 그 사이
import json, os, sys, time
import numpy as np, pandas as pd, yfinance as yf
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'public', 'trend')
F = json.load(open(os.path.join(OUT, 'flows.json'))); TK = F.get('tk', {})
syms = sorted({v['s'] for v in TK.values()})
if not syms: print('no tickers'); sys.exit(0)
# 미국과 한국은 거래일·시간대가 달라서 따로 받는다 (같이 받으면 날짜가 하루씩 어긋남)
D = {}
for mk in ('us', 'kr'):
    ss = sorted({v['s'] for v in TK.values() if v['m'] == mk})
    if not ss: continue
    # 야후가 장이 끝나고 몇 시간 뒤 최근 하루를 빈칸으로 줄 때가 있음(12/18 다시 돌린 스캔: 미국이 12/17 → 12/16으로 뒤로 가 센 물길 신호가 사라짐)
    #   → 이미 적힌 날짜보다 앞선 종가만 오면 세 번까지 다시 받고, 그래도 그러면 앞선 파일을 그대로 둠 (뒤로 가지 않게)
    try: _prev = json.load(open(os.path.join(OUT, 'flows_px.json'))).get(mk) or ''
    except Exception: _prev = ''
    dd = None
    for _k in range(3):
        try: dd = yf.download(ss, period='2y', interval='1d', auto_adjust=True, group_by='ticker', threads=True, progress=False)
        except Exception as e: print('download fail', mk, e); dd = None
        try: _new = max(str(dd[s]['Close'].dropna().index[-1].date()) for s in ss if s in dd.columns.get_level_values(0) and dd[s]['Close'].notna().any()) if dd is not None else ''
        except Exception: _new = ''
        if _new >= _prev: break
        print('야후 종가가', mk, _new or '없음', '까지만 옴 · 이미', _prev, '→ 다시 받음'); dd = None
        if _k < 2: time.sleep(90)
    if dd is None:
        if _prev: print('flows_px:', mk, '종가를 못 받아 앞선 파일을 그대로 둠'); sys.exit(3)
        continue
    # 장이 아직 안 끝난 날의 막대(장중 가격)는 뺀다 — 손으로 돌리는 때가 장중이어도 종가만 쓰게
    import datetime as _dt
    from zoneinfo import ZoneInfo as _Z
    _tz, _cl = (_Z('America/New_York'), (16, 15)) if mk == 'us' else (_Z('Asia/Seoul'), (15, 45))
    _now = _dt.datetime.now(_tz); _open = _now.weekday() < 5 and (_now.hour, _now.minute) < _cl
    for s in ss:
        try:
            x = dd[s].dropna(subset=['Close'])
            if _open and len(x) and x.index[-1].date() >= _now.date(): x = x.iloc[:-1]
            D[s] = x
        except Exception: pass
# 한국 시장 날씨: 미너비니는 시장이 하락 추세(지수가 200일선 아래)면 새로 사지 않는다. 미국 날씨로 한국 종목을 사지 않게 따로 잰다
KRM = None
try:
    ix = yf.download(['^KS11', '^KQ11'], period='2y', interval='1d', auto_adjust=True, group_by='ticker', threads=True, progress=False)
    def ist(c):
        c = c.dropna(); px = float(c.iloc[-1]); m50 = float(c.tail(50).mean()); m200 = float(c.tail(200).mean()); m200p = float(c.iloc[-221:-21].mean())
        return dict(px=round(px, 1), a50=bool(px > m50), a200=bool(px > m200), up200=bool(m200 > m200p), off=round((px/float(c.tail(252).max())-1)*100, 1), d=str(c.index[-1].date()))
    ks, kq = ist(ix['^KS11']['Close']), ist(ix['^KQ11']['Close'])
    tone = 'bad' if ((not ks['a200'] and not kq['a200']) or (not ks['a200'] and not ks['up200'])) else 'ok' if (ks['a50'] and ks['a200'] and ks['up200']) else 'meh'
    KRM = dict(ks=ks, kq=kq, tone=tone)
except Exception as e: print('krmk fail', e)
T = {}; last = {}
def rows(ss, D, T, last):
    for s in ss:
        x = D.get(s)
        if x is None: continue
        if len(x) < 220: continue
        c, h, v = x['Close'], x['High'], x['Volume']; r = c.pct_change(); v50 = v.rolling(50).mean().shift(1)
        acc = int(((r >= 0.02) & (v >= 1.5*v50)).tail(50).sum()); dis = int(((r <= -0.02) & (v >= 1.5*v50)).tail(50).sum())
        px = float(c.iloc[-1]); r1m = float(px/c.iloc[-22]-1); r3m = float(px/c.iloc[-64]-1); off = float(px/h.tail(252).max()-1)
        a50 = bool(px > c.tail(50).mean()); a200 = bool(px > c.tail(200).mean())
        m50s = c.rolling(50).mean(); h50 = [bool(c.iloc[-1 - k] > m50s.iloc[-1 - k]) for k in (21, 5, 0)]   # 한 달 전·1주 전·지금 50일선 위였나 — 같은 종목으로 '물이 늘었나' (해기 2026-12-03)
        st = 'ride' if (a50 and a200 and r1m > 0 and acc >= dis) else 'turn' if (a50 and r1m > 0) else 'out' if (not a50 and r1m < 0) else 'wait'
        # 사는 자리(간이): 추세 조건(150·200일선 위, 정배열, 200일선 한 달 오름, 1년 저가 +30%, 고가 -25% 안) + 30일 고점(피벗)을 거래량 1.4배로 넘음
        sp = None
        try:
            cv, hv, lv, vv = c.values, h.values, x['Low'].values, v.values; t = len(cv)-1
            m50, m150, m200 = cv[-50:].mean(), cv[-150:].mean(), cv[-200:].mean(); m200p = cv[-221:-21].mean()
            tt = px > m150 and px > m200 and m150 > m200 and m200 > m200p and m50 > m150 and px > m50 and px >= lv[-252:].min()*1.3 and px >= hv[-252:].max()*0.75
            piv = lambda b: hv[b-30:b].max(); v50b = lambda b: vv[b-50:b].mean(); tight = lambda b: 1 - lv[b-10:b].min()/hv[b-10:b].max()
            if tt:
                if cv[t] > piv(t) and cv[t-1] <= piv(t-1) and vv[t] >= 1.4*v50b(t) and tight(t) <= 0.12 and cv[t] <= piv(t)*1.05: sp = '오늘 돌파'
                else:
                    for b in (t-1, t-2, t-3):
                        if cv[b] > piv(b) and cv[b-1] <= piv(b-1) and vv[b] >= 1.4*v50b(b) and tight(b) <= 0.12:
                            if piv(b) < cv[t] <= piv(b)*1.05 and cv[b:t+1].min() > piv(b): sp = '돌파 뒤 5% 안'
                            break
                if sp is None and tight(t+1) <= 0.12 and 0 <= piv(t+1)/cv[t]-1 <= 0.03: sp = '피벗 코앞'
        except Exception: pass
        # 센 물길 사는 자리 (2026-12-18 해기 "1등 수익률 방식 클로드 계좌에 이식"): 정배열(추세 조건)인 종목이 오른 날 20일 고점을 넘고 거래량이 50일 평균의 1.3배 이상. 물 높이 4↑인지는 앱이 지도에서 봄.
        #   해기 "지도가 생긴 이후부터 기준으로 만들자": 지도가 생긴 12/02~12/17(12거래일, 지도 종목 138개, 조합 1,280개)에서 가장 잘 나온 조합(+14.2%, 낙폭 -6.7%, S&P500 -3.7%). 손절·크기·절반 팔기는 앱(index.html clFlow)에서 정함.
        #   그 구간에선 눌림목·10일 고점을 더해도 결과가 같았고(돈이 네 종목에 다 들어감) 더 사기는 나빴어서 돌파만, 더 사기 없이
        fs = None
        try:
            if tt and cv[t] > cv[t-1] and vv[t] >= 1.3*vv[t-50:t].mean() and cv[t] > hv[t-20:t].max(): fs = '돌파'
        except Exception: pass
        # 손절(스캔과 같은 식): 10일 저점 아래 1%, 단 산 값의 -8%보다 깊지 않고 -3%보다 얕지 않게 — Claude 계좌가 물길 종목(한국 포함)을 살 때 씀
        stp = round(min(max(float(x['Low'].tail(10).min())*0.99, px*0.92), px*0.97), 2) if sp else None
        T[s] = dict(px=round(px, 2), r1m=round(r1m*100, 1), r3m=round(r3m*100, 1), off=round(off*100, 1), a50=a50, a200=a200, h50=h50, acc=acc, dis=dis, st=st, **({'sp': sp, 'stop': stp} if sp else {}), **({'fs': fs, 'fd': str(x.index[-1].date())} if fs else {}))
        last[s] = str(x.index[-1].date())
rows(syms, D, T, last)
def agg(names):
    xs = [T[TK[c]['s']] for c in names if c in TK and TK[c]['s'] in T]
    if not xs: return None
    return dict(n=len(xs), r1m=round(float(np.median([x['r1m'] for x in xs])), 1), ride=sum(x['st'] == 'ride' for x in xs), turn=sum(x['st'] == 'turn' for x in xs), out=sum(x['st'] == 'out' for x in xs),
                acc=sum(x['acc'] for x in xs), dis=sum(x['dis'] for x in xs), a50h=[sum(bool(x['h50'][i]) for x in xs) for i in range(3)])
FL = {}
for f in F['flows']:
    names = list(dict.fromkeys(list(f.get('big', [])) + [c for b in f['br'] for c in b['cos']]))
    FL[f['id']] = dict(all=agg(names), br={b['n']: agg(b['cos']) for b in f['br']})
# 물길 + 미너비니: 엔진이 낸 사는 신호(agrade.json brk)를 날마다 적어 두고, 물길에 있던 것과 없던 것의 그 뒤 수익을 견준다 (flows_hits.json에 쌓임)
HITS = []
try:
    HP = os.path.join(OUT, 'flows_hits.json')
    try: HITS = json.load(open(HP))
    except Exception: HITS = []
    AG = json.load(open(os.path.join(OUT, 'agrade.json')))
    ok = lambda x: x.get('st') in ('new', 'run') and (x.get('pw') or 0) >= 2 and x.get('tr') != 'down'
    FM = {}
    for f in F['flows']:
        def put(c, b):
            k = TK.get(c)
            if not k or k['m'] != 'us': return
            on = (ok(b) or (not (b.get('pw') or 0) > 0 and ok(f))) if b else ok(f)
            o = FM.get(k['s'])
            if not o or (on and not o['on']): FM[k['s']] = dict(fl=f['k'], br=b['n'] if b else None, on=bool(on))
        for b in f['br']:
            for c in b['cos']: put(c, b)
        for c in f.get('big', []): put(c, None)
    # 새로 찾은 회사(co2, flow_fill.py)의 신호는 on에 섞지 않고 f2에 따로: 어느 물길·갈래와 하는 일이 맞나, 신호 날 그 물이 살아 있었나 (1/8부터 '짝 있는 회사'가 나은지 재는 자료)
    F2 = {}
    for f in F['flows']:
        for o in [f] + f['br']:
            for c in o.get('co2') or []:
                on2 = bool(ok(o) or (o is not f and not (o.get('pw') or 0) > 0 and ok(f))); q = F2.get(c['s'])
                if not q or (on2 and not q['on']): F2[c['s']] = dict(k=f['k'], b=None if o is f else o['n'], on=on2, pw=(o.get('pw') or f.get('pw') or 0), d=c.get('d'))
    have = {(h['s'], h['d']) for h in HITS}
    FBK = {f['k']: f for f in F['flows']}
    def prof(x, m):
        # 신호가 난 순간의 모습 — 나중에 잘 간 신호와 못 간 신호를 견줘 '닮은 종목'을 찾는 데 쓴다 (나중엔 다시 못 구함)
        f = FBK.get(m.get('fl')) or {}; b = next((y for y in f.get('br', []) if y['n'] == m.get('br')), None) or {}
        who = (f.get('who') or []) + (b.get('who') or []); first = min([w['d'] for w in who if len(w.get('d', '')) >= 7] or [None], default=None) if who else None
        t = T.get(x['s'], {})
        return dict(rs=x.get('rs'), vol=x.get('vol'), dist=x.get('dist'), eps=x.get('eps'), rev=x.get('rev'), cg=x.get('cg'), ty=x.get('ty'), fw=x.get('fw'), g=x.get('g'),
                    mk=(AG.get('mk') or {}).get('sit'), fst=f.get('st'), fpw=f.get('pw'), ftr=f.get('tr'), bst=b.get('st'), bpw=b.get('pw'), btr=b.get('tr'), who=len(who), first=first,
                    acc=t.get('acc'), dis=t.get('dis'), off=t.get('off'), r1m=t.get('r1m'), r3m=t.get('r3m'))
    for x in (AG.get('brk') or []) if AG.get('model') else []:
        m = FM.get(x['s'], {})
        if (x['s'], AG['asof']) in have:
            for h in HITS:
                if h['s'] == x['s'] and h['d'] == AG['asof'] and 'prof' not in h: h['prof'] = prof(x, m)
            continue
        HITS.append(dict(s=x['s'], d=AG['asof'], px=x['px'], stop=x.get('stop'), g=x.get('cg') or x.get('g'), why=(x.get('pr') or [''])[0], fl=m.get('fl'), br=m.get('br'), on=bool(m.get('on')), prof=prof(x, m), **({'f2': F2[x['s']]} if x['s'] in F2 and not m else {})))
    # 그날의 선택을 굳혀 적기: claude.json은 종목마다 판단을 하나만 들고 있어서 같은 종목을 다시 판단하면 옛 신호의 판단이 사라지고,
    # 계좌의 '한 일'(tl)도 60줄만 남는다 → 판단 마감(신호 다음 장 시작 전, 앱 clDL과 같음)이 지나면 신호 줄에 한 번 적고 다시 안 바꾼다
    try:
        import re, datetime as dt, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import closed_day
        KST = dt.timezone(dt.timedelta(hours=9)); now = dt.datetime.now(KST)
        CJ = json.load(open(os.path.join(OUT, 'claude.json'))); AC = json.load(open(os.path.join(OUT, 'acct.json')))
        tm = lambda x: dt.datetime.fromisoformat(str(x['t']).replace('Z', '+00:00'))
        try: CK = json.load(open(os.path.join(OUT, 'claude_ch.json')))   # 도전자 계좌 판단 (12/19): 같은 신호를 새 규칙으로 따로 판단한 것
        except Exception: CK = None
        def cjudge(sym, d, J=None):
            J = CJ if J is None else J
            dl = closed_day.next_open('kr' if sym[:6].isdigit() else 'us', d)   # 휴장일·서머타임까지 맞춘 다음 장 시작 (2026-12-25)
            if now < dl + dt.timedelta(hours=2): return None   # 아직 판단이 들어올 수 있음 → 굳히지 않음
            def ok(x):
                try: return x if (x and dl - dt.timedelta(days=30) <= tm(x) < dl) else None
                except Exception: return None
            Y, N = ok((J.get('yes') or {}).get(sym)), ok((J.get('no') or {}).get(sym))
            return ('yes', Y) if (Y and (not N or tm(N) <= tm(Y))) else ('no', N) if N else ('', None)
        def acts(k, pat):
            A = AC.get(k) or {}; S = set()
            for r in A.get('tl') or []:
                for t in (r[1] or []):
                    m = re.match(r'^([A-Z][A-Z0-9.\-]*) \d+주 ' + pat, str(t))
                    if m: S.add((m.group(1), r[0]))
            return S
        # 미너비니 = 앱 겨루기의 '미너비니' 계좌. 12/30 신호부터 lab(고친 규칙), 그 전 신호는 그때 굴리던 mm 기록 그대로 (지난 줄은 안 바꿈)
        NEW = '2026-12-30'; pick = lambda old, new: {b for b in old if b[1] < NEW} | {b for b in new if b[1] >= NEW}
        buys = lambda k: {tuple(b) for b in (AC.get(k) or {}).get('buys') or []}   # buys = [종목, 신호 날]
        MB = pick(buys('mm'), buys('lab')); MO = pick(acts('mm', '살 주문'), acts('lab', '살 주문'))
        CB = buys('cl')
        for h in HITS:
            k = (h['s'], h['d'])
            if 'cl' not in h:
                j = cjudge(*k)
                if j:
                    h['cl'] = j[0]
                    if j[1] and j[1].get('conf'): h['clc'] = j[1]['conf']
                    if j[1] and j[1].get('rv'): h['clv'] = j[1]['rv']   # 그 판단에 쓴 규칙 버전
            if CK and CK.get('start') and h['d'] >= CK['start'] and 'ch' not in h:   # 도전자가 생긴 뒤 신호만. 한 번 적으면 안 바꿈
                j = cjudge(k[0], k[1], CK)
                if j:
                    h['ch'] = j[0]; h['chv'] = (j[1] or {}).get('rv') or CK.get('rv')
                    if j[1] and j[1].get('conf'): h['chc'] = j[1]['conf']
            if k in MB: h['mm'] = 1
            if k in MO: h['mmo'] = 1
            if k in CB: h['clb'] = 1
    except Exception as e: print('hits freeze fail', e)
    HITS = HITS[-5000:]   # 배우려고 쌓는 기록이라 지우지 않는다 (1건 0.4KB, 5000건 = 약 2MB)
    json.dump(HITS, open(HP, 'w'), ensure_ascii=False, separators=(',', ':'))
    need = sorted(({h['s'] for h in HITS} | {'SPY'}) - set(D))   # SPY: 같은 기간 시장과 견주려고
    if need:
        try:
            dd = yf.download(need, period='1y', interval='1d', auto_adjust=True, group_by='ticker', threads=True, progress=False)
            for s in need:
                try: D[s] = (dd[s] if isinstance(dd.columns, pd.MultiIndex) else dd).dropna(subset=['Close'])
                except Exception: pass
        except Exception as e: print('hits download fail', e)
    # 신호 순간의 수급 숫자 채우기 (2026-12-30): 큰 거래량 상승일·하락일(acc·dis), 고점에서 얼마나(off), 한 달·석 달 수익(r1m·r3m)이
    #   지도에 있는 종목만 적혀서 신호 29개 중 26개가 빈칸이었음 → 지도 밖 신호도 신호 날까지의 일봉으로 같은 식으로 셈.
    #   신호 날이 지난 뒤에 채운 줄은 bf=1 (그 뒤 배당 보정으로 값이 조금 다를 수 있음). 이미 적힌 값은 안 바꿈
    def at_sig(sym, d):
        x = D.get(sym)
        if x is None or not len(x): return None
        late = str(x.index[-1].date()) > d; x = x.loc[:d]
        if not len(x) or str(x.index[-1].date()) != d: return None
        c, hh, v = x['Close'], x['High'], x['Volume']; r = c.pct_change(); v50 = v.rolling(50).mean().shift(1); n = len(c); px = float(c.iloc[-1])
        big = lambda m: int((m & (v >= 1.5*v50)).tail(50).sum()) if n >= 100 else None   # 50일 창이 다 차야 셈 (막 상장한 종목은 빈칸)
        return dict(acc=big(r >= 0.02), dis=big(r <= -0.02), off=round((px/float(hh.tail(252).max())-1)*100, 1) if n >= 22 else None,
                    r1m=round((px/float(c.iloc[-22])-1)*100, 1) if n >= 22 else None, r3m=round((px/float(c.iloc[-64])-1)*100, 1) if n >= 64 else None, late=late)
    for h in HITS:
        p = h.get('prof')
        if not p or p.get('acc') is not None or p.get('bf'): continue
        try: o = at_sig(h['s'], h['d'])
        except Exception as e: o = None; print('prof fill fail', h['s'], e)
        if not o: continue
        late = o.pop('late')
        for k, q in o.items():
            if p.get(k) is None: p[k] = q
        if late: p['bf'] = 1
    json.dump(HITS, open(HP, 'w'), ensure_ascii=False, separators=(',', ':'))   # 채운 값도 기록에 남김 (아래 결과 칸은 날마다 다시 세는 값이라 여기 안 적음)
    # 같은 기간 시장(S&P500 = SPY 종가)과 견주기: 장이 다 빠진 때 난 신호가 전부 틀린 것으로 읽히지 않게 (해기 2026-12-12 "그날의 장에 따라서도")
    #  mret = 신호 날 종가 → 결과 잰 날 종가의 시장 수익, ex = ret - mret (%p). 손절에 닿은 신호는 닿은 날까지의 시장 수익(hmret)도 적는다
    MC = {}
    try: MC = {str(i.date()): float(v) for i, v in D['SPY']['Close'].items()}
    except Exception as e: print('hits market fail', e)
    mkr = lambda a, b: round((MC[b]/MC[a]-1)*100, 1) if (a in MC and b in MC) else None
    for h in HITS:
        x = D.get(h['s']); h['now'] = None; h['ret'] = None; h['mret'] = None; h['ex'] = None
        if x is None or not len(x): continue
        ld = str(x.index[-1].date())
        if ld > h['d']:   # 신호 다음 날부터의 수익만 (같은 날이면 아직 결과 없음)
            h['now'] = round(float(x['Close'].iloc[-1]), 2); h['ret'] = round((h['now']/h['px']-1)*100, 1); h['asof'] = ld
            h['mret'] = mkr(h['d'], ld); h['ex'] = round(h['ret'] - h['mret'], 1) if h['mret'] is not None else None
            lows = x['Low'][x.index > h['d']]; lo = float(lows.min())
            if h.get('stop') and lo <= h['stop']:   # 손절선에 닿은 적 있음
                h['hit'] = 1; h['hmret'] = mkr(h['d'], str(lows[lows <= h['stop']].index[0].date()))
except Exception as e: print('hits fail', e)
# 지도 장부(flows_track.json): 종목이 물길·갈래에 처음 보인 날과 그때 마지막 종가를 적어 둔다 — flows.json엔 종목별 올린 날이 없어서,
# 나중에 '지도에 올린 날부터 어느 물길이 잘됐나'를 보려면 지금부터 적어야 한다. 장부를 시작한 날 이미 있던 종목은 seed=1 (그날 새로 올린 게 아님).
# 한 물길 안에서는 종목마다 한 줄(같은 물길의 갈래만 바뀌면 새 줄이 아님 — br를 고치고 옛 갈래는 brs에 남김. 12/06 K뷰티 갈래가 둘로 나뉘며 5종목이 '새로 올린 것'으로 잘못 적혀 고침).
# 물길에서 빠지면 out(빠진 날)·opx(그때 종가)를 적고 줄은 남긴다
TRK = None
try:
    import datetime as _d2
    TP = os.path.join(OUT, 'flows_track.json'); today = str(_d2.datetime.now(_d2.timezone(_d2.timedelta(hours=9))).date())
    try: TR = json.load(open(TP)); seed = False
    except Exception: TR = []; seed = True
    cur = {}
    for f in F['flows']:
        for b in f['br']:
            for c in b['cos']: cur.setdefault((c, f['id']), (f, b))
        for c in f.get('big', []): cur.setdefault((c, f['id']), (f, None))
    def lastpx(sym):
        x = D.get(sym)
        return (round(float(x['Close'].iloc[-1]), 2), str(x.index[-1].date())) if x is not None and len(x) else None
    opened = {(r['nm'], r['fid']): r for r in TR if not r.get('out')}
    for k, r in opened.items():
        if k not in cur:
            p = lastpx(r['s']); r['out'] = today
            if p: r['opx'], r['od'] = p
        else:
            inb = [b['n'] for b in cur[k][0]['br'] if k[0] in b['cos']]
            if r.get('br') not in inb and (inb[0] if inb else None) != r.get('br'):   # 적힌 갈래에 더는 없음 → 지금 갈래로 고치고 옛 갈래를 남김
                r.setdefault('brs', []).append([today, r.get('br')]); r['br'] = inb[0] if inb else None
    for k, (f, b) in cur.items():
        if k in opened: continue
        tk = TK.get(k[0]); p = lastpx(tk['s']) if tk else None
        if not p: continue   # 가격을 못 받은 종목은 받는 날 적는다
        b = b or {}
        TR.append(dict(nm=k[0], s=tk['s'], m=tk['m'], fid=f['id'], fl=f['k'], br=b.get('n'), at=today, d=p[1], px=p[0], fst=f.get('st'), fpw=f.get('pw'), ftr=f.get('tr'),
                       bst=b.get('st'), bpw=b.get('pw'), btr=b.get('tr'), who=len((f.get('who') or []) + (b.get('who') or [])), **({'seed': 1} if seed else {})))
    json.dump(TR, open(TP, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('flows_track', len(TR), 'open', sum(not r.get('out') for r in TR))
    # 돌아보기(앱 물길 탭 '지도에 올린 뒤 어디가 잘됐나'): 올린 날 값에서 지금까지(빠진 종목은 빠진 날까지), 올린 다음 장부터만 셈
    def rret(r):
        if r.get('out'): return (r['opx']/r['px']-1)*100 if r.get('opx') and r.get('od', '') > r['d'] else None
        p = lastpx(r['s']); return (p[0]/r['px']-1)*100 if p and p[1] > r['d'] else None
    G = {}
    for r in TR:
        v = rret(r); g = G.setdefault(r['fid'], dict(id=r['fid'], n=0, a=[], w=[])); g['n'] += 1; g['k'] = r['fl']
        if v is not None:
            g['a'].append(v)
            if not r.get('seed'): g['w'].append(v)
    mean = lambda a: [round(sum(a)/len(a), 1), len(a)] if a else None
    TRK = dict(n=len(TR), since=min(r['at'] for r in TR) if TR else None, f=[dict(id=g['id'], k=g['k'], n=g['n'], all=mean(g['a']), new=mean(g['w'])) for g in G.values()])
except Exception as e: print('track fail', e)
us = [last[v['s']] for v in TK.values() if v['m'] == 'us' and v['s'] in last]; kr = [last[v['s']] for v in TK.values() if v['m'] == 'kr' and v['s'] in last]
# 새로 찾은 회사의 가격·상태: 앱의 물길 자세히에서만 보여 줌. t와 따로 두어 위 숫자들은 하나도 안 바뀜
T2 = {}
try:
    import flow_tidy
    for mk in ('us', 'kr'):
        ss = sorted({c['s'] for f in F['flows'] for c in flow_tidy.co2_of(f) if (c.get('m') or 'us') == mk} - set(T))
        if not ss: continue
        dd = yf.download(ss, period='2y', interval='1d', auto_adjust=True, group_by='ticker', threads=True, progress=False); D2 = {}; lim = (max(us) if us else None) if mk == 'us' else (max(kr) if kr else None)
        for s in ss:
            try:
                x = dd[s].dropna(subset=['Close']); D2[s] = x.loc[:lim] if lim else x   # 지도 회사와 같은 날 종가까지만
            except Exception: pass
        rows(ss, D2, T2, {})
        for s in sorted(set(D2) - set(T2)):   # 상장한 지 얼마 안 돼 200일선이 없는 회사(리프토프 LFTO 같은 곳): 50일선과 한 달·석 달만으로
            x = D2[s]; c = x['Close']; n = len(x)
            if n < 51: continue
            r = c.pct_change(); big = x['Volume'] >= 1.5*x['Volume'].rolling(50).mean().shift(1); px = float(c.iloc[-1]); r1m = px/float(c.iloc[-22]) - 1; a50 = bool(px > c.tail(50).mean())
            acc, dis = int(((r >= 0.02) & big).tail(50).sum()), int(((r <= -0.02) & big).tail(50).sum())
            T2[s] = dict(px=round(px, 2), r1m=round(r1m*100, 1), r3m=round((px/float(c.iloc[-64]) - 1)*100, 1) if n >= 64 else None, off=round((px/float(x['High'].max()) - 1)*100, 1), a50=a50, a200=None, acc=acc, dis=dis,
                         st='ride' if a50 and r1m > 0 and acc >= dis else 'turn' if a50 and r1m > 0 else 'out' if not a50 and r1m < 0 else 'wait', n=n)
except Exception as e: print('t2 fail', e)
out = dict(us=max(us) if us else None, kr=max(kr) if kr else None, t=T, t2=T2, f=FL, hits=HITS, krmk=KRM, trk=TRK)
json.dump(out, open(os.path.join(OUT, 'flows_px.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('flows_px', len(T), '/', len(syms), 'us', out['us'], 'kr', out['kr'], {k: (v['all'] or {}).get('ride') for k, v in FL.items()})
