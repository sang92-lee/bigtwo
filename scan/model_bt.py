MODEL_VERSION = 'v3'   # 버전 기록: scan/MODEL.md
# ---- v3: 산 뒤 판단 훅의 기본값 (연구실 exp36에서 구움. 꺼진 값은 시험만 하고 안 쓰는 것) ----
import numpy as np
PYR = 0; PYR_G = 0.05; PYR_K = 0.5; PYR_W = 0.25; PYR_BE = 1; PYR_OK = 0; ROT = 0; ROT_MAX = 0.0; ROT_AGE = 10; NADD = []; NROT = []
X_DEF = 0; X_MPBAD = 0; X_MSBAD = 0; X_DD = 0; X_ROTBAD = 0; PK = [1.0]
X_PROG = 0; X_HALT = 0; X_CUSH = 0; X_BQ = 0; PRB = [0, 0]
X_CSURE = 0; CU_ = [0.0]; X_RAD = 0; X_ROK = 0.05; X_RBAD = 0.05; X_RBEH = 0
X_TS = 0; X_TSOK = 0; X_RQ = 0
TC_ = 0.0
X_SWN = 3; X_CLGOK = 0; X_BEMID = 0; X_MPOK = 0; X_MPMID = 0; X_SWIN = 0; X_CLOK = 0; X_FH = 0; X_MSMID = 0; X_BF = 0; X_BFP = 0.03; X_BFOK = 0; X_REB = 0; X_EXP = 0; STOPD = {}
REBV = None
X_ENB = 0; DTE = None; X_EON = 0; X_ERN = 0.10; X_ERNH = 0; X_ERNOK = 0; NERN = []; EARNM = None
X_TRM = 0; M20V_ = None
X_NOBAD = 0; X_BADW = 0
X_MSADP = 0; X_BD = 0; X_BDG = 0.2; X_VIO = 0; X_STG = 0
X_PE = 0; PEM = None; EPX = None; X_HALF = 0
X_ESZ = 0; X_ECU = 0.10; X_VIOH = 0; X_BW = 0; NESZ = []
def MPK_(k, mp):
    if X_MPOK and OKm[k]: return X_MPOK
    if X_MPMID and not OKm[k] and not BADm[k]: return X_MPMID
    return mp
REBV = None
def REB_(k):
    global REBV
    if REBV is None or len(REBV) != CV.shape[1]: REBV = np.zeros(CV.shape[1], bool)
    REBV[:] = False
    if not X_REB: return REBV
    for j, (k0, e0) in list(STOPD.items()):
        if k <= k0 or k-k0 > X_REB: 
            if k-k0 > X_REB: del STOPD[j]
            continue
        c, c1 = CV[k, j], CV[k-1, j]
        if not np.isnan(c) and not np.isnan(c1) and c > e0 and c1 <= e0 and VV_[k, j] >= 1.4*V50[k-1, j] and not BADm[k]: REBV[j] = True; del STOPD[j]
    return REBV
STOPD = {}
import io, contextlib
_g = io.StringIO()
with contextlib.redirect_stdout(_g):
    # 숙련도 '하' 원칙을 책에 더 가깝게 다시 정의하고 같은 잣대로 다시 잰다
    import io, contextlib
    _f = io.StringIO()
    with contextlib.redirect_stdout(_f):
        # 15차: 확실할 때 몰기 — '확실' 자리엔 큰 위험·큰 비중, 나머지는 보통
        import os, json, numpy as np
        os.environ['PX']='px15y.pkl'; os.environ['PER']='18y'
        YR=[]; LEV, LMODE, RATE = 1.0, 'always', 0.07; SURE=None; SR_RISK, SR_W = 0.035, 0.5; ROOM=False; ROOM_MAX=0.05; HALF_R=0; TSTOP=0; TRL=0.2; ATRM=0; ATRK=0; CLIMAX=0; CL_HALF=0; S50=0; S50G=0.0; PUP=1.25; PDN=0.6; BE0=3; MS0=0.08; RMUL=None; LEADX=0; LEAD_G=0.5; PROG2=0; RANK2=0; RANKM=None; CL_G=0.25; CL_AGE=5; JIT=0; JR=np.random.default_rng(0); BE_R=3; MAXSTOP=0.08; DEF=0
        import json, numpy as np
        # 10차: 아직 안 넣은 미너비니 원칙 — 미국만, 계좌 시뮬레이션
        import json, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
        # 7차: 계좌 시뮬레이션 — 실제 계좌처럼 동시 보유 종목 수·현금·위험 %를 지키며 5년 굴리기
        import json, numpy as np, pandas as pd
        # 3차: 사는 쪽 검증 (매도는 엔진 2: 손절 최대 8%, 본전 3R, +20% 뒤 최고가 -20%)
        import pickle, json, subprocess, numpy as np, pandas as pd, yfinance as yf
        # 미너비니 엔진 과거 검증: 매수(추세 템플릿 + RS70 + 조여진 박스 + 거래량 돌파) → 보유 규칙(손절·본전·따라 올리기·강할 때 일부·50일선·시간 손절)
        import pickle, sys, json, numpy as np, pandas as pd, yfinance as yf
        import os; D = pickle.load(open(os.environ.get('PX', 'px3y.pkl'), 'rb'))
        spy = yf.download('SPY', period=os.environ.get('PER', '6y'), auto_adjust=True, progress=False)
        if isinstance(spy.columns, pd.MultiIndex): spy.columns = spy.columns.get_level_values(0)
        idx = spy.index
        C = pd.DataFrame({k: v['Close'] for k, v in D.items()}).reindex(idx)
        H = pd.DataFrame({k: v['High'] for k, v in D.items()}).reindex(idx)
        Lo = pd.DataFrame({k: v['Low'] for k, v in D.items()}).reindex(idx)
        V = pd.DataFrame({k: v['Volume'] for k, v in D.items()}).reindex(idx)
        # RS 순위 (책: 1년 가중 수익률, 최근 분기 2배)
        rs = 0.4 * C.pct_change(63) + 0.2 * C.pct_change(126) + 0.2 * C.pct_change(189) + 0.2 * C.pct_change(252)
        RSR = rs.rank(axis=1, pct=True) * 100
        m50, m150, m200 = C.rolling(50).mean(), C.rolling(150).mean(), C.rolling(200).mean()
        hi52, lo52 = H.rolling(252).max(), Lo.rolling(252).min()
        tt = (C > m150) & (C > m200) & (m150 > m200) & (m200 > m200.shift(21)) & (m50 > m150) & (m50 > m200) & (C > m50) & (C >= lo52 * 1.3) & (C >= hi52 * 0.75)
        v50 = V.rolling(50).mean()
        piv = H.rolling(30).max().shift(1)                      # 박스 고점(최근 30일)
        depth = 1 - Lo.rolling(60).min() / H.rolling(60).max()  # 박스 깊이
        tight = 1 - Lo.rolling(10).min().shift(1) / H.rolling(10).max().shift(1)  # 돌파 전 10일 흔들림
        dry = V.rolling(10).mean().shift(1) / v50                # 거래량 마름
        brk = (C > piv) & (C.shift(1) <= piv.shift(1)) & (V >= 1.4 * v50) & (C <= piv * 1.05)
        S = spy['Close']; mk_ok = (S > S.rolling(50).mean()) & (S > S.rolling(200).mean()) & (S.rolling(50).mean() > S.rolling(50).mean().shift(10))
        mk_bad = S < S.rolling(200).mean()

        def entries(rs_min=70, need_tight=True, need_dry=False, mkt='any'):
            sig = tt & brk & (RSR >= rs_min) & (depth <= 0.35)
            if need_tight: sig &= tight <= 0.12
            if need_dry: sig &= dry < 1.0
            if mkt == 'ok': sig = sig & mk_ok.values[:, None]
            if mkt == 'notbad': sig = sig & (~mk_bad).values[:, None]
            sig.iloc[:260] = False
            return [(t, s) for t, s in zip(*np.where(sig.values))]


        O = pd.DataFrame({k: v['Open'] for k, v in D.items()}).reindex(idx)
        CV, LV, OV, HV = C.values, Lo.values, O.values, H.values
        # 업종 (나스닥 목록의 현재 업종) → 날마다 업종 강도 = 업종 안 RS 중앙값의 순위
        raw = subprocess.run(['curl', '-s', '-m', '60', '-A', 'Mozilla/5.0', 'https://api.nasdaq.com/api/screener/stocks?tableonly=true&download=true'], capture_output=True, text=True).stdout
        IND = {r['symbol'].strip(): (r.get('industry') or '').strip() for r in json.loads(raw)['data']['rows']}
        ind = pd.Series({c: IND.get(c, '') for c in C.columns})
        groups = {g: [c for c in C.columns if ind[c] == g] for g in set(ind) if g and (ind == g).sum() >= 3}
        GM = pd.DataFrame({g: RSR[cols].median(axis=1) for g, cols in groups.items()})
        GR = GM.rank(axis=1, pct=True)  # 업종 순위(1=최강)
        GRs = pd.DataFrame({c: GR[ind[c]] if ind[c] in GR else np.nan for c in C.columns}).reindex(columns=C.columns)
        lead = RSR.copy() * np.nan
        for g, cols in groups.items():
            lead[cols] = RSR[cols].rank(axis=1, ascending=False)  # 업종 안 순위
        # 상대강도 선 = 주가 ÷ S&P500, 1년 최고 근처
        RL = C.div(S, axis=0); rlhi = RL >= RL.rolling(252).max() * 0.98
        # VCP: 60일을 20일씩 셋으로 나눠 흔들림이 점점 작아지나
        rng = lambda a, b: H.shift(a).rolling(b - a).max() / Lo.shift(a).rolling(b - a).min() - 1
        r1, r2, r3 = rng(40, 60), rng(20, 40), rng(1, 20)
        vcp = (r3 < r2) & (r2 < r1) & (r3 <= 0.15)
        dry = V.rolling(10).mean().shift(1) / v50 < 1.0
        base5 = (C.shift(1) < H.rolling(60).max().shift(1) * 0.97)  # 돌파 전 최소 몇 주 고점 아래에서 쉼
        def ent(mask):
            sig = tt & brk & (RSR >= 70) & (depth <= 0.35) & (tight <= 0.12) & (~mk_bad).values[:, None] & mask
            sig.iloc[:260] = False
            return [(t, s) for t, s in zip(*np.where(sig.fillna(False).values))]
        ONE = pd.DataFrame(True, index=C.index, columns=C.columns)
        def trade(i, j, add=False):
            e = CV[i, j]; n = len(idx); stop = max(np.nanmin(LV[i - 9:i + 1, j]) * 0.99, e * 0.92); r0 = 1 - stop / e; peak = e
            units, cost, added = 1.0, e, False
            for k in range(i + 1, min(n, i + 252)):
                c, l, o = CV[k, j], LV[k, j], OV[k, j]
                if np.isnan(c): break
                if l <= stop:
                    px = min(o, stop) if not np.isnan(o) else stop
                    return units * px / cost - units * 1.0 if False else (px * units - cost_total(units, cost)) / e, k - i
                g = c / e - 1; peak = max(peak, c)
                if add and not added and k - i <= 15 and c >= e * 1.05 and c <= e * 1.10:
                    units, added = 1.5, True; cost = (e * 1 + c * 0.5) / 1.5
                    stop = max(stop, e)  # 더 샀으면 첫 매수 본전 지킴
                if g >= 3 * r0: stop = max(stop, e)
                if g >= 0.2: stop = max(stop, peak * 0.8)
            k = min(n, i + 252) - 1
            return (CV[k, j] * units - cost_total(units, cost)) / e, k - i
        cost_total = lambda u, c: u * c
        def run(E, tag, add=False):
            X = [trade(i, j, add) for i, j in E if i < len(idx) - 5]
            r = np.array([x[0] for x in X]); w, l = r[r > 0], r[r <= 0]
            o = dict(tag=tag, n=len(r), win=round(len(w)/len(r)*100,1), avgW=round(w.mean()*100,1), avgL=round(l.mean()*100,1), exp=round(r.mean()*100,2),
                     payoff=round(w.mean()/-l.mean(),2), big=round((r>=0.5).mean()*100,1), worst=round(r.min()*100,1), per_yr=round(len(r)/5))
            print(json.dumps(o, ensure_ascii=False)); return o

        SIGV = (tt & brk & (RSR >= 70) & (depth <= 0.35) & (tight <= 0.12)).fillna(False).values
        SIGV[:260] = False
        GA = (((RSR >= 90) & vcp) | ((GRs >= 0.8) & (lead <= 2))).fillna(False).values
        GB = ((RSR >= 90) | (GRs >= 0.8) | vcp).fillna(False).values
        RSv = RSR.values
        OKm, BADm = mk_ok.values, mk_bad.values
        NT = len(idx); START = 260
        def sim(risk=0.01, maxpos=6, grades='ABC', regime=True, maxw=0.25, bear_buy=True):
            cash, pos, eq_hist, trades = 1.0, {}, [], []
            for k in range(START, NT):
                # 1) 보유 종목 정리 (엔진 2 규칙)
                for j in list(pos):
                    p = pos[j]; c, l, o = CV[k, j], LV[k, j], OV[k, j]
                    if np.isnan(c): cash += (1-TC_)*p['sh'] * CV[k - 1, j]; trades.append(CV[k - 1, j] / p['e'] - 1); del pos[j]; continue
                    if l <= p['stop']:
                        px = min(o, p['stop']) if not np.isnan(o) else p['stop']
                        cash += (1-TC_)*p['sh'] * px; trades.append(px / p['e'] - 1); del pos[j]; continue
                    g = c / p['e'] - 1; p['peak'] = max(p['peak'], c)
                    if g >= 3 * p['r0']: p['stop'] = max(p['stop'], p['e'])
                    if g >= 0.2: p['stop'] = max(p['stop'], p['peak'] * 0.8)
                eq = cash + sum(p['sh'] * (CV[k, j] if not np.isnan(CV[k, j]) else p['e']) for j, p in pos.items())
                eq_hist.append(eq)
                # 2) 새로 사기 (오늘 종가)
                if len(pos) >= maxpos: continue
                if BADm[k] and not bear_buy: continue
                rk = risk * ((1.25 if OKm[k] else 0.5 if BADm[k] else 1.0) if regime else 1.0)
                cand = []
                for j in np.where(SIGV[k])[0]:
                    if j in pos: continue
                    g = 'A' if GA[k, j] else 'B' if GB[k, j] else 'C'
                    if g not in grades: continue
                    cand.append(('ABC'.index(g), -RSv[k, j], j, g))
                for _, _, j, g in sorted(cand):
                    if len(pos) >= maxpos: break
                    e = CV[k, j]; stop = max(np.nanmin(LV[k - 9:k + 1, j]) * 0.99, e * 0.92); r0 = 1 - stop / e
                    gk = {'A': 1.0, 'B': 0.66, 'C': 0.5}[g]
                    val = min(eq * rk * gk / r0, eq * maxw, cash)
                    if val < eq * 0.02: continue
                    pos[j] = dict(e=e, sh=val / e, stop=stop, r0=r0, peak=e); cash -= val
            eq = np.array(eq_hist); yrs = len(eq) / 252
            dd = (eq / np.maximum.accumulate(eq) - 1).min()
            r = np.array(trades)
            return dict(cagr=round((eq[-1] ** (1 / yrs) - 1) * 100, 1), mdd=round(dd * 100, 1), final=round(eq[-1], 2), n=len(r), win=round((r > 0).mean() * 100, 1) if len(r) else 0)

        PIV = piv.values; HV_, VV = H.values, V.values
        hi52v = (C / H.rolling(252).max()).values
        dvol = (C * V.rolling(50).mean()).values
        strong = ((C - Lo) / (H - Lo + 1e-9) >= 0.5).values           # 돌파일 종가가 하루 범위 위쪽 절반
        # 2단계 시작(200일선 위로 올라선 날)부터 몇 번째 박스인가: 그 뒤 '30일 신고가 돌파' 횟수
        above = (C > m200).values; nb = np.zeros_like(CV); cnt = np.zeros(CV.shape[1])
        brkv = brk.fillna(False).values
        for k in range(1, len(CV)):
            cnt[~above[k]] = 0; cnt += brkv[k] & above[k]; nb[k] = cnt
        def sim(mask=None, pivot_entry=False, prog=False, fast_hold=False, risk=0.0125, maxpos=6, maxw=0.25):
            cash, pos, EQ, tr = 1.0, {}, [], []; streak = []
            SG = SIGV & (mask if mask is not None else True)
            for k in range(START, NT):
                for j in list(pos):
                    p = pos[j]; c, l, o = CV[k, j], LV[k, j], OV[k, j]
                    if np.isnan(c): cash += (1-TC_)*p['sh']*CV[k-1, j]; tr.append(CV[k-1, j]/p['e']-1); del pos[j]; continue
                    if X_STG and not p.get('sg') and p['stop'] < p['e']:
                        lv_ = p['e']*(1-0.5*p['r0'])
                        if l <= lv_ and lv_ > p['stop']:
                            px_ = min(o, lv_) if not np.isnan(o) else lv_
                            cash += (1-TC_)*p['sh']*px_*0.5; p['sh'] *= 0.5; p['sg'] = 1; tr.append(px_/p['e']-1)
                    if l <= p['stop']:
                        px = min(o, p['stop']) if not np.isnan(o) else p['stop']
                        if X_REB and px < p['e']: STOPD[j] = (k, p['e'])
                        cash += (1-TC_)*p['sh']*px; tr.append(px/p['e']-1); streak.append(px > p['e']); del pos[j]; continue
                    g = c/p['e']-1; p['peak'] = max(p['peak'], c); p['age'] += 1
                    dchg = c/CV[k-1, j]-1 if not np.isnan(CV[k-1, j]) else 0
                    if X_ESZ and EARNM[k, j] and g < X_ECU:
                        mx_ = X_ESZ*(EQ[-1] if EQ else 1.0)
                        if p['sh']*c > mx_:
                            fr_ = 1-mx_/(p['sh']*c); cash += (1-TC_)*p['sh']*c*fr_; p['sh'] *= (1-fr_); NESZ.append(k)
                    if X_EON and EARNM[k, j] and g < X_ERN and not (X_ERNOK and OKm[k]):
                        if X_ERNH:
                            if not p.get('eh'): cash += (1-TC_)*p['sh']*c*0.5; p['sh'] *= 0.5; p['eh'] = 1; tr.append(g); streak.append(g > 0); NERN.append(k)
                        else:
                            cash += (1-TC_)*p['sh']*c; tr.append(g); streak.append(g > 0); del pos[j]; NERN.append(k); continue
                    if X_BF and p['age'] <= X_BF and g <= -X_BFP and not (X_BFOK and OKm[k]):
                        cash += (1-TC_)*p['sh']*c; tr.append(g); streak.append(False); del pos[j]; continue
                    if CLIMAX and not (X_CLOK == 1 and not OKm[k]) and not (X_CLOK == 2 and OKm[k]) and X_CLOK != 3 and g >= (X_CLGOK if (X_CLGOK and OKm[k]) else CL_G) and p['age'] >= CL_AGE and c/CV[k-15, j]-1 >= 0.25 and (dchg >= p.get('maxd', 0) or (o > CV[k-1, j]*1.03)) and dchg > 0:
                        if CL_HALF and not p.get('clh'):
                            cash += (1-TC_)*p['sh']*c*0.5; p['sh'] *= 0.5; p['clh'] = 1; tr.append(g); streak.append(True)
                        elif not CL_HALF:
                            cash += (1-TC_)*p['sh']*c; tr.append(g); streak.append(True); del pos[j]; continue
                    p['maxd'] = max(p.get('maxd', 0), dchg)
                    if X_BD:
                        if dchg < p.get('mind', 0) and g >= X_BDG and p['age'] >= 10 and dchg <= -0.04 and VV_[k, j] >= 1.5*V50[k-1, j]:
                            cash += (1-TC_)*p['sh']*c; tr.append(g); streak.append(g > 0); del pos[j]; continue
                        p['mind'] = min(p.get('mind', 0), dchg)
                    if X_BW and p['age'] >= 5 and not np.isnan(CV[k-5, j]):
                        wch_ = c/CV[k-5, j]-1
                        if wch_ < p.get('minw', 0) and g >= 0.2 and wch_ <= -0.10 and p['age'] >= 15:
                            cash += (1-TC_)*p['sh']*c; tr.append(g); streak.append(g > 0); del pos[j]; continue
                        p['minw'] = min(p.get('minw', 0), wch_)
                    if X_VIO and p['age'] <= X_VIO and g < 0.05:
                        nv = int(c < M20V_[k, j]) + int(LV[k, j] < LV[k-1, j] < LV[k-2, j] < LV[k-3, j]) + int(dchg < 0 and VV_[k, j] >= 1.5*V50[k-1, j])
                        if nv >= 2 and X_VIOH:
                            if not p.get('vh'): cash += (1-TC_)*p['sh']*c*0.5; p['sh'] *= 0.5; p['vh'] = 1
                        elif nv >= 2:
                            cash += (1-TC_)*p['sh']*c; tr.append(g); streak.append(g > 0); del pos[j]; continue
                    if S50 and g >= S50G and p['age'] >= 5 and c < M50V[k, j] and VV_[k, j] >= 1.5*V50[k, j]:
                        cash += (1-TC_)*p['sh']*c; tr.append(g); streak.append(g > 0); del pos[j]; continue
                    if (fast_hold or X_FH) and g >= 0.2 and p['age'] <= 15: p['hold'] = k + 40
                    if (TSTOP and p['age'] >= TSTOP and g < 0.05) or (X_TS and p['age'] >= X_TS and g < 0.05 and not (X_TSOK and OKm[k])):
                        cash += (1-TC_)*p['sh']*c; tr.append(g); streak.append(g > 0); del pos[j]; continue
                    if HALF_R and not p.get('half') and g >= HALF_R*p['r0']:
                        cash += (1-TC_)*p['sh']*c*0.5; p['sh'] *= 0.5; p['half'] = 1; tr.append(g); streak.append(True); p['stop'] = max(p['stop'], p['e'])
                    if g >= (X_BEMID if (X_BEMID and not OKm[k]) else BE_R)*p['r0']: p['stop'] = max(p['stop'], p['e'])
                    if ATRK and g >= 0.2: p['stop'] = max(p['stop'], p['peak']*(1-p['tr']))
                    if X_TRM and (g >= 0.2 or p.get('big')):
                        if not p.get('big'): p['big'] = 1; p['fast'] = p['age'] <= 15
                        mv = M50V[k, j] if (X_TRM in (1, 3) or (X_TRM == 4 and not p['fast'])) else M20V_[k, j]
                        if p['age'] >= 3 and c < mv: cash += (1-TC_)*p['sh']*c; tr.append(g); streak.append(g > 0); del pos[j]; continue
                    if LEADX and (g >= LEAD_G or p.get('lead')):
                        p['lead'] = 1
                        if c < M50V[k, j]*0.98:
                            cash += (1-TC_)*p['sh']*c; tr.append(g); streak.append(g > 0); del pos[j]; continue
                        p['stop'] = max(p['stop'], p['e'])
                    elif g >= 0.2 and k >= p.get('hold', 0) and X_TRM in (0, 3): p['stop'] = max(p['stop'], p['peak']*0.8)
                if cash < 0: cash *= 1 + RATE/252
                eq = cash + sum(p['sh']*(CV[k, j] if not np.isnan(CV[k, j]) else p['e']) for j, p in pos.items()); EQ.append(eq)
                if PYR:
                    rkp = risk*(1.25 if OKm[k] else 0.5 if BADm[k] else 1.0)
                    for j in list(pos):
                        p = pos[j]; c_ = CV[k, j]
                        if SG[k, j] and p.get('adds', 0) < PYR and p['age'] >= 5 and c_ >= p['e']*(1+PYR_G) and not (PYR_OK and not OKm[k]):
                            val = min(eq*rkp*PYR_K/max(p['r0'], 0.04), eq*PYR_W - p['sh']*c_, cash)
                            if val > eq*0.01:
                                e0 = p['e']; p['e'] = (p['sh']*p['e'] + val)/(p['sh'] + val/c_); p['sh'] += val/c_; cash -= val; p['adds'] = p.get('adds', 0)+1; NADD.append(k)
                                if PYR_BE: p['stop'] = max(p['stop'], e0)
                if ROT and not (X_ROTBAD and BADm[k]) and (len(pos) >= maxpos if not (X_MPOK or X_MPMID) else len(pos) == MPK_(k, maxpos)) and any(GA[k, j] and j not in pos for j in np.where(SG[k])[0]):
                    jj = min(pos, key=lambda x: (CV[k, x]/pos[x]['e'] if not np.isnan(CV[k, x]) else 9))
                    q_ = pos[jj]; g_ = CV[k, jj]/q_['e']-1
                    rmx = (X_ROK if OKm[k] else X_RBAD if BADm[k] else ROT_MAX) if X_RAD else ROT_MAX
                    if X_RBEH:
                        wk = [x for x in pos if not np.isnan(CV[k, x]) and (CV[k, x] < M50V[k, x] or RSv[k, x] < 70) and (X_RBEH == 1 or CV[k, x]/pos[x]['e']-1 <= 0.10)]
                        if wk: jj = min(wk, key=lambda x: CV[k, x]/pos[x]['e']); q_ = pos[jj]; g_ = CV[k, jj]/q_['e']-1; rmx = 9
                        else: rmx = -9
                    if X_RQ:
                        brs = max((RSv[k, j2] for j2 in np.where(SG[k])[0] if GA[k, j2] and j2 not in pos), default=0)
                        if not (brs >= RSv[k, jj] + X_RQ): rmx = -9
                    if g_ <= rmx and q_['age'] >= ROT_AGE:
                        cash += (1-TC_)*q_['sh']*CV[k, jj]; tr.append(g_); streak.append(g_ > 0); del pos[jj]; NROT.append(k)
                mpk = X_MPBAD if (X_MPBAD and BADm[k]) else MPK_(k, maxpos)
                if len(pos) >= mpk and not (ROOM and SURE is not None and (SURE[k] & SIGV[k]).any() and OKm[k]): continue
                if DEF and BADm[k] and not BADm[k-1]:
                    for jj in list(pos):
                        q_ = pos[jj]; c_ = CV[k, jj]
                        if np.isnan(c_): continue
                        if DEF == 1: q_['stop'] = max(q_['stop'], c_*0.95)
                        elif DEF == 2 and c_ < q_['e']: cash += (1-TC_)*q_['sh']*c_; tr.append(c_/q_['e']-1); streak.append(False); del pos[jj]
                rk = risk*(1.25 if OKm[k] else 0.5 if BADm[k] else 1.0)
                if X_EXP and len(tr) >= 10 and np.mean(tr[-10:]) < 0 and not OKm[k]: rk *= 0.5
                if X_PROG:
                    if BADm[k]: PRB[0] = 1; PRB[1] = len(streak)
                    elif PRB[0] and (any(CV[k, jj]/pp['e']-1 >= 0.10 for jj, pp in pos.items() if not np.isnan(CV[k, jj])) or any(streak[PRB[1]:])): PRB[0] = 0
                    if PRB[0] and not BADm[k]: rk *= 0.5
                if X_NOBAD and BADm[k]: rk = 0.0
                if X_BADW and BADm[k]: rk *= X_BADW/0.5
                if X_HALT and len(streak) >= 5 and sum(streak[-5:]) <= 1 and not OKm[k]: rk = 0.0
                if X_CUSH:
                    cu = sum(pp['sh']*(CV[k, jj]-pp['e']) for jj, pp in pos.items() if not np.isnan(CV[k, jj]))/max(eq, 1e-9)
                    if cu < X_CUSH: rk *= 0.5
                    CU_[0] = cu
                if X_DD:
                    PK[0] = max(PK[0], eq)
                    if eq < PK[0]*(1-X_DD): rk *= 0.5
                if prog:   # 최근 4번 중 이긴 수로 크기 조절 (미너비니: 잘 될 때 늘리고 안 될 때 줄임)
                    w = sum(streak[-4:]); rk *= {0: 0.5, 1: 0.75, 2: 1.0, 3: 1.5, 4: 2.0}[w] if len(streak) >= 4 else 1.0
                if RMUL is not None: rk *= RMUL[k]
                if PROG2 and len(streak) >= 2: rk *= PUP if all(streak[-2:]) else PDN if not any(streak[-2:]) else 1.0
                cand = sorted(((0 if GA[k, j] else 1), (0 if (not RANK2 or RANKM[k, j]) else 1), -RSv[k, j] + JIT*JR.normal(), j) for j in np.where(SG[k] | REB_(k))[0] if j not in pos and not (X_EON and EARNM[k, j]) and not (X_ENB and 1 <= DTE[k, j] <= X_ENB) and (GA[k, j] or GB[k, j] or REBV[j]))
                for gi, _r2, _, j in cand:
                    if len(pos) >= mpk and not (ROOM and SURE is not None and SURE[k, j] and OKm[k]): break
                    e = EPX[k, j] if (X_PE and PEM[k, j]) else CV[k, j]
                    stop = max(np.nanmin(LV[k-9:k+1, j])*0.99, e*(1-(X_MSBAD if (X_MSBAD and BADm[k]) else X_MSMID if (X_MSMID and not OKm[k]) else (min(MAXSTOP, max(0.05, 0.5*float(np.mean([x for x in tr[-10:] if x > 0] or [0])))) if (X_MSADP and len(tr) >= 10) else MAXSTOP)))) if not (X_PE and PEM[k, j]) else max(np.nanmin(LV[k-9:k, j])*0.99, e*(1-MAXSTOP))
                    if ATRM: stop = max(np.nanmin(LV[k-9:k+1, j])*0.99, e*(1-min(max(ATRM*ATRP[k, j], 0.04), 0.12))) if np.isfinite(ATRP[k, j]) else stop
                    if stop >= e: stop = e*0.93
                    r0 = 1-stop/e; sure = SURE is not None and SURE[k, j] and OKm[k]
                    if sure and ROOM:
                        want = min(eq*SR_RISK/r0, eq*SR_W)
                        for jj in sorted(pos, key=lambda x: CV[k, x]/pos[x]['e']):
                            if cash >= want or jj == j: break
                            q = pos[jj]; g_ = CV[k, jj]/q['e']-1
                            if g_ > ROOM_MAX: break
                            cash += (1-TC_)*q['sh']*CV[k, jj]; tr.append(g_); streak.append(g_ > 0); del pos[jj]
                    qf = 1.0
                    if X_BQ:
                        rg_ = HV[k, j]-LV[k, j]
                        okc = rg_ > 0 and (CV[k, j]-LV[k, j])/rg_ >= 0.75; okv = VV_[k, j] >= 1.5*V50[k-1, j]
                        qf = 1.0 if ((okc and okv) if X_BQ == 1 else okv if X_BQ == 2 else okc) else 0.5
                    if rk <= 0: continue
                    val = min(eq*(SR_RISK if (sure and not (X_CSURE and CU_[0] < X_CSURE) and not (X_SWIN and len(streak) >= X_SWN and sum(streak[-X_SWN:]) < X_SWIN)) else rk*qf*(1.0 if gi == 0 else 0.66))/r0, eq*(SR_W if sure else maxw), cash + (LEV-1)*eq*(1 if (LMODE=='always' or (LMODE=='ok' and OKm[k]) or (LMODE=='okwin' and OKm[k] and len(streak)>=3 and sum(streak[-3:])>=2)) else 0))
                    if val < eq*0.02: continue
                    if X_ESZ and 1 <= DTE[k, j] <= 3: val = min(val, eq*X_ESZ)
                    pos[j] = dict(e=e, sh=val*(1-TC_)/e, stop=stop, r0=r0, peak=max(e, CV[k, j]), age=0, tr=(min(max(ATRK*ATRP[k, j], 0.10), 0.30) if ATRK and np.isfinite(ATRP[k, j]) else TR)); cash -= val
                    if X_PE and PEM[k, j] and j in pos and CV[k, j] <= stop:
                        qq_ = pos.pop(j); cash += (1-TC_)*qq_['sh']*CV[k, j]; tr.append(CV[k, j]/e-1); streak.append(False)
                    if pivot_entry: pass  # 오늘 종가 평가는 다음 날부터
            EQ = np.array(EQ); yrs = len(EQ)/252; r = np.array(tr)
            YR.clear(); YR.extend(EQ.tolist()); return dict(cagr=round((EQ[-1]**(1/yrs)-1)*100, 1), mdd=round((EQ/np.maximum.accumulate(EQ)-1).min()*100, 1), n=len(r), peryr=round(len(r)/yrs, 1),
                        win=round((r > 0).mean()*100, 1), avgw=round(r[r > 0].mean()*100, 1), avgl=round(r[r <= 0].mean()*100, 1))

        yi = idx[START:]
        A_ = GA & SIGV
        SUP = ((RSR >= 95) & vcp & (GRs >= 0.8)).fillna(False).values      # 최상: RS 95 + VCP + 주도 업종
        RV = ((RSR >= 90) & vcp & (GRs >= 0.8) & (lead <= 3)).fillna(False).values
        def half():
            e=np.array(YR); m=np.where(yi.year<=2017)[0][-1]
            return round(((e[m])**(252/(m+1))-1)*100,1), round(((e[-1]/e[m])**(252/(len(e)-m-1))-1)*100,1)
        def go(t, tstop=0, sure=None, sr=0.035, sw=0.5, lev=1.0, mode='always', **kw):
            global TP, TR, LEV, LMODE, SURE, SR_RISK, SR_W, TSTOP; TSTOP = tstop; TP, TR, LEV, LMODE, SURE, SR_RISK, SR_W = 0, TRL, lev, mode, sure, sr, sw
            o = sim(risk=kw.pop('risk',0.0175), **kw); h = half(); e=np.array(YR)
            y = {yy: round((e[yi.year==yy][-1]/e[yi.year==yy][0]-1)*100) for yy in (2013,2017,2020,2022)}
            print(f"{t:40s} 연 {o['cagr']:5.1f}%  최대하락 {o['mdd']:6.1f}%  | 앞 {h[0]}% 뒤 {h[1]}% | {y}", flush=True)
        import pickle
        from datetime import date
        Q = pickle.load(open('sec_q.pkl', 'rb'))
        cols = list(C.columns); n = len(cols); NI = len(idx)
        EG, RG, EA, RA, HAS = (np.full((NI, n), np.nan) for _ in range(5))
        def yoy(rows):
            # rows: (end, filed, val) → [(filed, growth, prev growth)]
            out = []; by = {r[0]: r for r in rows}
            ends = sorted(by)
            for i, e in enumerate(ends):
                de = date.fromisoformat(e)
                pe = [x for x in ends[:i] if 350 <= (de - date.fromisoformat(x)).days <= 380]
                if not pe: continue
                v, pv = by[e][2], by[pe[-1]][2]
                g = (v / pv - 1) if pv > 0 else (1.0 if v > 0 else -1.0)
                out.append((by[e][1], e, max(-1, min(g, 5))))
            return out
        dts = np.array(idx.values, dtype='datetime64[D]')
        for j, s in enumerate(cols):
            q = Q.get(s)
            if not q: continue
            for key, G, A in (('eps', EG, EA), ('rev', RG, RA)):
                Y = yoy(q[key]); prev = None
                for f, e, g in sorted(Y, key=lambda x: x[1]):
                    k = np.searchsorted(dts, np.datetime64(f) + 1)   # 공시 다음 날부터
                    if k < NI:
                        G[k:, j] = g
                        A[k:, j] = (g - prev) if prev is not None else np.nan
                    prev = g
            HAS[:, j] = 1
        jn=cols.index('NVDA') if 'NVDA' in cols else 0; kk=np.searchsorted(dts, np.datetime64('2024-06-03')); print('점검 NVDA 2024-06 EPS 성장', EG[kk,jn], '매출', RG[kk,jn], '가속', EA[kk,jn], flush=True)
        cov = np.isfinite(EG[START:]).mean(); print('실적 자료 있는 종목', int(np.nansum(HAS[0])), '/', n, ' 날·종목 비율', round(cov*100), '%', flush=True)
        nz = lambda X: np.nan_to_num(X, nan=-9)
        E1 = nz(EG) >= 0.25
        E2 = E1 & (nz(RG) >= 0.20)
        E3 = E2 & (nz(EA) > 0)
        E4 = E2 & (nz(EA) > 0) & (nz(RA) > 0)
        # 거래 하나하나 승률 (신호 + 실적)
        def tradestats(mask):
            sig = SIGV & (GA | GB) & mask; ks, js = np.where(sig); ks, js = ks[ks >= START], js[ks >= START]
            R = []
            for k, j in zip(ks, js):
                e = CV[k, j]; stop = max(np.nanmin(LV[k-9:k+1, j])*0.99, e*0.92); r0 = 1-stop/e; pk = e; out = None
                for t in range(k+1, min(k+400, NI)):
                    l, c = LV[t, j], CV[t, j]
                    if np.isnan(c): out = CV[t-1, j]/e-1; break
                    if l <= stop: out = stop/e-1; break
                    g = c/e-1; pk = max(pk, c)
                    if g >= 3*r0: stop = max(stop, e)
                    if g >= 0.2: stop = max(stop, pk*0.8)
                if out is None: out = CV[min(k+399, NI-1), j]/e-1
                R.append(out)
            R = np.array(R); return f"{len(R)}번 · 승률 {round((R>0).mean()*100)}% · 평균 {R.mean()*100:+.1f}% · 이길 때 {R[R>0].mean()*100:+.0f}% · 질 때 {R[R<=0].mean()*100:.1f}%"
        ONEm = np.ones_like(SIGV)
        if 0:
         for t, M in ()  and (('전체(A·B)', ONEm), ('실적 자료 있음', np.isfinite(EG)), ('EPS +25%↑', E1), ('EPS 25%↑ + 매출 20%↑', E2), ('+ EPS 가속', E3), ('+ EPS·매출 둘 다 가속', E4), ('EPS 마이너스 성장', nz(EG) < 0)):
            print('거래:', t.ljust(22), tradestats(M), flush=True)
        # 파워 플레이: 8주(40일) 안에 +90% 이상 → 3주(15일) 깃발, 깊이 25% 이하 → 깃발 고점 거래량 돌파
        run = (H.rolling(40).max().shift(15) / Lo.rolling(60).min().shift(15)) >= 1.9
        flag = (1 - Lo.rolling(15).min() / H.rolling(15).max()) <= 0.25
        fh = H.rolling(15).max().shift(1)
        PPv = (run & flag.shift(1) & (C > fh) & (C.shift(1) <= fh.shift(1)) & (V >= 1.4 * v50) & (C > m50)).fillna(False).values
        PPv[:START] = False
        print('파워 플레이 신호(15년)', int(PPv.sum()), flush=True)
        print('거래: 파워 플레이 단독', (lambda: (globals().__setitem__('SIGV', PPv) or tradestats(ONEm)))() if False else '', flush=True)
        S0, GA0, GB0 = SIGV.copy(), GA.copy(), GB.copy()
        SIGV = S0 | PPv; GA = GA0 | PPv; GB = GB0 | PPv
        print('거래: 엔진 + 파워 플레이', tradestats(ONEm), flush=True)

        # 시장 판단 2: 주도주 돌파 수(미너비니: 지수보다 대장주들이 먼저 말한다)
        brd = pd.Series(SIGV.sum(1), index=idx).rolling(10).sum()
        pq = brd.rolling(500, min_periods=250)
        OK2 = (brd >= pq.quantile(0.6)).values; BAD2 = (brd <= pq.quantile(0.2)).values
        OK0, BAD0 = OKm.copy(), BADm.copy()
        def go3(t, mk='ma', half=0, **kw):
            global OKm, BADm, HALF_R
            HALF_R = half
            if mk == 'brd': OKm, BADm = OK2, BAD2
            elif mk == 'both': OKm, BADm = OK0 | OK2, BAD0 & BAD2
            else: OKm, BADm = OK0, BAD0
            go(t, **kw); OKm, BADm = OK0, BAD0; HALF_R = 0


        # 에피소드 피벗: 시가가 전날 종가보다 8%↑ 갭, 거래량 50일 평균 3배↑, 종가가 시가 위, 52주 고점 25% 안, 50일선 위
        EPv = ((O > C.shift(1)*1.08) & (V >= 3*v50) & (C >= O) & (C >= H.rolling(252).max()*0.75) & (C > m50)).fillna(False).values
        EPv[:START] = False
        print('에피소드 피벗 신호', int(EPv.sum()), flush=True)
        S0, GA0, GB0 = SIGV.copy(), GA.copy(), GB.copy()
        def g5(t, ep=False, ep_sure=False, be=3, ms=0.08, df=0, **kw):
            global SIGV, GA, GB, BE_R, MAXSTOP, DEF, TRL
            SIGV, GA, GB = (S0 | EPv, GA0 | EPv, GB0 | EPv) if ep else (S0, GA0, GB0)
            BE_R, MAXSTOP, DEF, TRL = be, ms, df, 0.2
            base = dict(sure=(PPv | EPv) if ep_sure else PPv, sr=0.035, sw=0.5, mk='both', risk=0.02); base.update(kw)
            go3(t, **base)

        # 1) 새내기주 첫 박스: 상장 40~250거래일, 상장 뒤 최고가 돌파(거래량 1.4배), 박스 깊이 35% 안, 최근 3개월 수익 상위 20%
        age = C.notna().cumsum()
        ath = H.cummax().shift(1)
        v20 = V.rolling(20, min_periods=10).mean()
        dep20 = 1 - Lo.rolling(30, min_periods=15).min() / H.rolling(30, min_periods=15).max()
        r63 = C.pct_change(40).rank(axis=1, pct=True)
        IPOv = ((age >= 40) & (age <= 250) & (C > ath) & (C.shift(1) <= ath.shift(1)) & (V >= 1.4 * v20) & (dep20 <= 0.35) & (r63 >= 0.8) & (C <= ath * 1.05)).fillna(False).values
        IPOv[:START] = False
        print('새내기주 첫 박스 신호', int(IPOv.sum()), flush=True)
        # 2) 기관 매집: 50일 동안 오른 날 거래량 / 내린 날 거래량
        up = (C > C.shift(1)); udr = (V.where(up, 0).rolling(50).sum() / V.where(~up, 0).rolling(50).sum().replace(0, np.nan))
        UD = udr.values
        ACC = np.nan_to_num(UD, nan=0) >= 1.25
        print('매집(상승/하락 거래량 1.25↑) 비율', round(float((ACC & S0).sum() / max(1, S0.sum())) * 100), '% of 신호', flush=True)
        def g6(t, ipo=False, ipo_sure=False, acc=None, **kw):
            global SIGV, GA, GB, BE_R, MAXSTOP, DEF, TRL
            BE_R, MAXSTOP, DEF, TRL = BE0, MS0, X_DEF, (0.99 if ATRK else 0.2)
            s_, a_, b_ = S0.copy(), GA0.copy(), GB0.copy()
            if ipo: s_ |= IPOv; a_ |= IPOv; b_ |= IPOv
            if acc == 'A': a_ = a_ | (b_ & ACC)            # 매집이면 B→A로 올림
            if acc == 'only': s_ = s_ & (ACC | PPv | (IPOv if ipo else False))
            SIGV, GA, GB = s_, a_, b_
            sure = PPv | (IPOv if ipo_sure else False)
            base = dict(sure=sure, sr=0.035, sw=0.5, mk='both', risk=0.02); base.update(kw)
            go3(t, **base)
            SIGV, GA, GB = S0, GA0, GB0

        # 같은 날 여러 신호 중 무엇을 먼저 사느냐(운)를 흔들어 8번씩 돌려 평균으로 비교
        import io, contextlib
        def robust(t, fn, seeds=8):
            global JIT, JR
            cg, md = [], []
            for sd in range(seeds):
                JIT, JR = 15.0, np.random.default_rng(sd)
                f = io.StringIO()
                with contextlib.redirect_stdout(f): fn()
                x = f.getvalue(); cg.append(float(x.split('연')[1].split('%')[0])); md.append(float(x.split('최대하락')[1].split('%')[0]))
            JIT = 0
            print(f"{t:30s} 평균 연 {np.mean(cg):5.1f}%  (최저 {min(cg):.1f} ~ 최고 {max(cg):.1f})  최대하락 평균 {np.mean(md):6.1f}%", flush=True)

        ATRP = ((H - Lo).rolling(14).mean() / C).values   # 하루 평균 흔들림(%)
        print('하루 흔들림 중앙값', round(float(np.nanmedian(ATRP[START:][SIGV[START:]]))*100, 1), '%', flush=True)
        GA_noind = (((RSR >= 90) & vcp)).fillna(False).values
        GA_wide = (((RSR >= 90) & vcp) | ((GRs >= 0.8) & (lead <= 3))).fillna(False).values
        def atr(m, kk):
            global ATRM, ATRK
            ATRM, ATRK = m, kk
        def run_with(ga=None, m=0, kk=0, **kw):
            global GA0
            old = GA0
            if ga is not None: GA0 = ga
            atr(m, kk); g6('x', **kw); atr(0, 0); GA0 = old

        # ===== VCP 책대로 =====
        # 돌파 후보 날마다: 왼쪽 고점(최근 130일 중 최고, 돌파 5일 전까지)부터 어제까지를 박스로 보고,
        # 4% 이상 되돌림을 '수축'으로 센다. 2~6번, 갈수록 얕아짐, 첫 수축 35% 이하, 마지막 10% 이하,
        # 마지막 수축 동안 거래량이 50일 평균보다 적음(마름).
        HV_, LV_, VV_ = H.values, Lo.values, V.values
        V50 = v50.values
        CAND = (tt & brk & (RSR >= 70)).fillna(False).values
        VLAST = 0.10
        def vcp_ok(k, j):
            a = max(0, k-130); hh = HV_[a:k-5, j]
            if len(hh) < 15 or np.all(np.isnan(hh)): return False
            st = a + int(np.nanargmax(hh))
            if k - st < 15: return False
            h, l = HV_[st:k, j], LV_[st:k, j]
            if np.isnan(h).any() or np.isnan(l).any(): return False
            cons = []; hi = h[0]; lo = l[0]; hi_i = 0; mode = 'down'
            for i in range(1, len(h)):
                if mode == 'down':
                    if l[i] < lo: lo = l[i]
                    if h[i] >= lo*1.04 and lo < hi*0.96:
                        cons.append((hi_i, 1-lo/hi)); mode = 'up'; hi = h[i]; hi_i = i
                else:
                    if h[i] > hi: hi = h[i]; hi_i = i
                    if l[i] <= hi*0.96: mode = 'down'; lo = l[i]
            if mode == 'down' and lo < hi*0.96: cons.append((hi_i, 1-lo/hi))
            if not (2 <= len(cons) <= 6): return False
            d = [c[1] for c in cons]
            if d[0] > 0.35 or d[-1] > VLAST: return False
            if any(d[i+1] >= d[i] for i in range(len(d)-1)): return False
            last = st + cons[-1][0]
            vv = VV_[last:k, j]
            return len(vv) > 0 and np.nanmean(vv) < V50[k-1, j]
        VCPB = np.zeros_like(CAND)
        ks, js = np.where(CAND)
        for k, j in zip(ks, js):
            if k >= START: VCPB[k, j] = vcp_ok(k, j)
        print('돌파 후보', int(CAND[START:].sum()), ' 그중 책대로 VCP', int(VCPB[START:].sum()), flush=True)
        RS90 = (RSR >= 90).fillna(False).values
        IND_B = ((GRs >= 0.8)).fillna(False).values
        def stage(vcp_book=False, climax=False):
            global GA0, GB0, S0, CLIMAX
            CLIMAX = 1 if climax else 0
            if vcp_book:
                S0 = (CAND & ((depth <= 0.35) & (tight <= 0.12)).fillna(False).values) | VCPB | PPv
                GA0 = (RS90 & VCPB) | PPv
                GB0 = RS90 | IND_B | VCPB | PPv

        VCPB10 = VCPB.copy()
        VLAST = 0.15
        VCPB15 = np.zeros_like(CAND)
        for k, j in zip(ks, js):
            if k >= START: VCPB15[k, j] = vcp_ok(k, j)
        print('책대로 VCP (마지막 15% 이하)', int(VCPB15[START:].sum()), flush=True)
        VS = vcp.fillna(False).values
        base = GA_noind | PPv
        def setA(extra):
            global GA0, GB0, S0
            S0 = S0s | extra; GA0 = base | (RS90 & extra); GB0 = GB0s | extra
        GA0 = base; S0s, GB0s = S0.copy(), GB0.copy()

        # ===== 실적 Code 33 (+마진 대신 'EPS 성장 > 매출 성장') =====
        C33 = np.zeros((NI, n), dtype=bool)
        for j, s_ in enumerate(cols):
            q = Q.get(s_)
            if not q: continue
            E_ = {e: (f, g) for f, e, g in yoy(q['eps'])}; R_ = {e: (f, g) for f, e, g in yoy(q['rev'])}
            ends = sorted(set(E_) & set(R_))
            for i in range(3, len(ends)):
                w = ends[i-3:i+1]
                eg = [E_[x][1] for x in w]; rg = [R_[x][1] for x in w]
                ok = all(eg[m+1] > eg[m] for m in range(3)) and all(rg[m+1] > rg[m] for m in range(3)) and eg[-1] > rg[-1] > 0
                f = max(E_[ends[i]][0], R_[ends[i]][0])
                k0 = np.searchsorted(dts, np.datetime64(f) + 1)
                if k0 < NI: C33[k0:k0+63, j] = ok      # 다음 분기 발표 전까지(약 3달)
        print('Code 33 날·종목 비율', round(float(C33[START:].mean())*100, 2), '%  · 돌파 신호 중', round(float((C33 & S0s)[START:].sum()/max(1, S0s[START:].sum()))*100, 1), '%', flush=True)
        # ===== 팔로스루 데이 =====
        SC_ = spy['Close'].reindex(idx).ffill().values; SV_ = spy['Volume'].reindex(idx).ffill().values
        FTD = np.zeros(NI, dtype=bool); state = 'none'; low = None; low_k = None; ftd_until = -1
        hi_ = np.maximum.accumulate(np.nan_to_num(SC_))
        for k in range(1, NI):
            c = SC_[k]
            if c < hi_[k] * 0.9 and state == 'none': state = 'down'; low = c; low_k = k
            if state == 'down':
                if c < low: low = c; low_k = k
                elif k - low_k >= 3 and c >= SC_[k-1] * 1.0125 and SV_[k] > SV_[k-1]:
                    state = 'ftd'; ftd_low = low
            if state == 'ftd':
                if c < ftd_low: state = 'down'; low = c; low_k = k
                else: FTD[k] = True
                if c >= hi_[k] * 0.98: state = 'none'
        print('팔로스루 데이 뒤 좋은 장으로 본 날', int(FTD[START:].sum()), flush=True)
        VS = vcp.fillna(False).values
        base = GA_noind | PPv
        GA0 = base; S0s, GB0s = S0.copy(), GB0.copy()
        E3s = E3
        def setG(extraA=None, sig_extra=None):
            global GA0, GB0, S0
            S0 = S0s.copy(); GA0 = base.copy(); GB0 = GB0s.copy()
            if extraA is not None: GA0 = GA0 | (S0 & extraA)
        def ftd_on(on):
            global OK2
            OK2 = (OK2b | FTD) if on else OK2b
        OK2b = OK2.copy() if hasattr(OK2, 'copy') else OK2

        # RS 선 신고가: 주가÷S&P 가 1년 최고의 98% 이상 (돌파일)
        RLv = rlhi.fillna(False).values
        # 박스 횟수: 200일선 위로 올라선 뒤 몇 번째 30일 신고가 돌파인가 (mmbt10 의 nb)
        NBv = nb
        # 분산일: S&P 가 0.2%↑ 내리고 거래량이 전날보다 많은 날, 25일 안 5번 이상 → 나쁜 장
        dd = (SC_[1:] < SC_[:-1]*0.998) & (SV_[1:] > SV_[:-1]); dd = np.concatenate([[False], dd])
        DD25 = np.convolve(dd.astype(int), np.ones(25, dtype=int))[:NI]
        DIST = DD25 >= 5
        print('분산일 5번↑ 날 비율', round(float(DIST[START:].mean())*100), '%', flush=True)
        BAD2b = BAD2.copy(); OK0b, BAD0b = OK0.copy(), BAD0.copy()
        def cfg(ftd=False, rsl=False, bc=False, dist=False):
            global OK2, BAD2, GA0, GB0, S0, OK0, BAD0
            S0 = S0s.copy(); GA0 = base.copy(); GB0 = GB0s.copy()
            OK2 = (OK2b | FTD) if ftd else OK2b
            BAD2 = BAD2b; OK0, BAD0 = OK0b, BAD0b
            if rsl: GA0 = GA0 | (S0 & RS90 & RLv)
            if bc:
                late = NBv >= 4
                GA0 = GA0 & ~late; GB0 = GB0 & ~late
            if dist:
                BAD2 = BAD2b | DIST; OK2 = OK2 & ~DIST; BAD0 = BAD0b | DIST; OK0 = OK0b & ~DIST

        M50V = m50.values
        RANKM = (RLv | ACC)     # 같은 등급이면 RS 선 신고가·기관 매집 종목부터
        # 분산일 책대로: 하락 0.2%↑ + 거래량 증가, 25거래일 지나거나 그날 종가보다 5%↑ 오르면 지움. 5개↑ = 압박(좋은 장 아님)
        DPR = np.zeros(NI, dtype=bool); live = []
        for k in range(1, NI):
            live = [(d, c0) for d, c0 in live if k - d < 25 and SC_[k] < c0 * 1.05]
            if SC_[k] < SC_[k-1]*0.998 and SV_[k] > SV_[k-1]: live.append((k, SC_[k]))
            DPR[k] = len(live) >= 5
        print('분산일 압박 날 비율(책대로)', round(float(DPR[START:].mean())*100), '%', flush=True)
        # 대장주 실패: 최근 20일 돌파 중 오늘 종가가 돌파가의 95% 아래인 비율
        FAILR = np.zeros(NI); FAIL_BAD = np.zeros(NI, dtype=bool); FAIL_MEH = np.zeros(NI, dtype=bool)
        sig_k = [np.where(S0s[k])[0] for k in range(NI)]
        for k in range(START, NI):
            tot = fl = 0
            for d in range(max(START, k-20), k):
                for j in sig_k[d]:
                    if np.isnan(CV[k, j]) or np.isnan(CV[d, j]): continue
                    tot += 1; fl += CV[k, j] < CV[d, j]*0.95
            if tot >= 10:
                FAILR[k] = fl/tot; FAIL_MEH[k] = fl/tot >= 0.6; FAIL_BAD[k] = fl/tot >= 0.75
        print('대장주 실패 많은 날', round(float(FAIL_MEH[START:].mean())*100), '%', flush=True)
        # 치트 진입: 추세 템플릿 + RS 80↑, 60일 고점보다 5~15% 아래에서 5일 좁은 쉼(5% 안) 뒤 그 고점 돌파
        hh60 = H.rolling(60).max().shift(1).values; h5 = H.rolling(5).max().shift(1).values; l5 = Lo.rolling(5).min().shift(1).values
        TTv = tt.fillna(False).values; RR = RSR.values
        CHEAT = TTv & (np.nan_to_num(RR) >= 80) & (CV <= hh60*0.95) & (CV >= hh60*0.85) & (h5/l5 - 1 <= 0.05) & (CV > h5) & (VV_ >= V50)
        CHEAT = np.nan_to_num(CHEAT).astype(bool); CHEAT[:START] = False
        print('치트 진입 신호', int(CHEAT.sum()), flush=True)
        LATE = NBv >= 4
        def full(on=True, risk=0.02, ms=0.08, be=3, mp=6, s50g=0.0, pup=1.25, pdn=0.6, **over):
            """on=True: 대조 80%대 엔진 (빠진 원칙 전부 책대로)"""
            global OK2, BAD2, GA0, GB0, S0, OK0, BAD0, CLIMAX, CL_HALF, CL_G, CL_AGE, S50, PROG2, RANK2, S50G, PUP, PDN, BE0, MS0
            S50G, PUP, PDN, BE0, MS0 = s50g, pup, pdn, be, ms
            cfg(ftd=True)
            if on:
                o = dict(vcp=1, ipo=1, cheat=1, late=1, dist=1, fail=1, climax=1, s50=1, prog=1, rank=1, c33=1); o.update(over)
                S0 = S0s | (CHEAT if o['cheat'] else False) | (IPOv if o['ipo'] else False) | (VCPB10 if o['vcp'] else False)
                GA0 = base | ((S0 & RS90 & VCPB10) if o['vcp'] else False) | ((S0 & C33) if o['c33'] else False)
                GB0 = GB0s | (CHEAT if o['cheat'] else False) | (IPOv if o['ipo'] else False) | (VCPB10 if o['vcp'] else False)
                if o['late']: GA0 = GA0 & ~LATE; GB0 = GB0 & ~LATE
                if o['dist']: OK0 = OK0 & ~DPR; OK2 = OK2 & ~DPR
                if o['fail']: OK0 = OK0 & ~FAIL_MEH; OK2 = OK2 & ~FAIL_MEH; BAD0 = BAD0 | FAIL_BAD; BAD2 = BAD2 | FAIL_BAD
                CLIMAX, CL_HALF, CL_G, CL_AGE = (1, 1, 0.5, 20) if o['climax'] else (0, 0, 0.25, 5)
                S50 = o['s50']; PROG2 = o['prog']; RANK2 = o['rank']
            else:
                CLIMAX = CL_HALF = S50 = PROG2 = RANK2 = 0
            g6('x', risk=risk, maxpos=mp, **({} if True else {}))
            CLIMAX = CL_HALF = S50 = PROG2 = RANK2 = 0



        # ===== 상황 나누기 =====
        # 상승장 시작 = 나쁜 장(지수 200일선 아래)이 끝나고 처음 '좋은 장' 이 된 날, 또는 팔로스루 데이 첫날
        OKc = OK0b | OK2b | FTD; BADc = BAD0b & BAD2b
        start = None; since = np.full(NI, 9999); seen_bad = True
        for k in range(NI):
            if BADc[k]: seen_bad = True; start = None
            elif OKc[k] and seen_bad: start = k; seen_bad = False
            if start is not None: since[k] = k - start
        EARLY = since <= 125            # 상승장 첫 6달
        LATEB = (since >= 320) & (since < 9999)   # 15달 넘은 상승장
        print('상승장 초입 날 비율', round(float(EARLY[START:].mean())*100), '%  끝물 비율', round(float(LATEB[START:].mean())*100), '%', flush=True)
        FIRST = (NBv <= 2)
        B3 = dict(s50g=0.2, pup=1.15, pdn=0.8, risk=0.025, mp=8, ms=0.10)
        def regime(eb=1.0, lc=1.0, early_a=False, late_b=False):
            global RMUL
            m = np.ones(NI); m[EARLY] *= eb; m[LATEB] *= lc; RMUL = m
            def run():
                global GA0, GB0
                full(True, **B3)
            if not (early_a or late_b): return run()
            # 등급 조정은 full() 안의 GA0 계산 뒤에 해야 해서 S0/GA0 를 덮어쓰는 래퍼
            import types
            orig = g6
            def g6w(*a, **k):
                global GA0, GB0
                if early_a: GA0 = GA0 | (S0 & EARLY[:, None] & (FIRST | IPOv | PPv))
                if late_b:
                    lateb = LATEB[:, None] & (NBv >= 3)
                    GA0 = GA0 & ~lateb
                return orig(*a, **k)
            globals()['g6'] = g6w
            try: run()
            finally: globals()['g6'] = orig


        # ===== 대장주 이어 사기 자리 =====
        # 3주 타이트: 주간 종가 3개가 1.5% 안 → 그 3주 고점 돌파 (추세 템플릿 + RS 80↑)
        Wc = C.resample('W-FRI').last(); w3 = (Wc.rolling(3).max()/Wc.rolling(3).min()-1 <= 0.015)
        w3d = w3.reindex(idx, method='ffill').shift(1).fillna(False)
        h15 = H.rolling(15).max().shift(1)
        TWT = (w3d & (C > h15) & (C.shift(1) <= h15.shift(1)) & tt & (RSR >= 80)).fillna(False).values
        # 21일선 되돌림: 추세 템플릿 + RS 90↑, 어제 저가가 21일선 3% 안까지 내려왔다가 오늘 어제 고가 위로 마감
        e21 = C.ewm(span=21).mean()
        PB = (tt & (RSR >= 90) & (Lo.shift(1) <= e21.shift(1)*1.03) & (Lo.shift(1) >= e21.shift(1)*0.97) & (C > H.shift(1)) & (C > e21)).fillna(False).values
        TWT[:START] = False; PB[:START] = False
        print('3주 타이트 신호', int(TWT.sum()), ' 21일선 되돌림 신호', int(PB.sum()), flush=True)
        def lead(twt=False, pb=False, hold=False, lg=0.5):
            global LEADX, LEAD_G, RMUL
            RMUL = None; LEADX, LEAD_G = (1 if hold else 0), lg
            orig = g6
            def g6w(*a, **k):
                global S0, GA0, GB0
                add = (TWT if twt else False) | (PB if pb else False)
                if twt or pb:
                    S0 = S0 | add; GB0 = GB0 | add; GA0 = GA0 | (add & RS90)
                return orig(*a, **k)
            globals()['g6'] = g6w
            try: full(True, **B3)
            finally: globals()['g6'] = orig; LEADX = 0

        # 진짜 대장주로만 좁힘: RS 97↑, 52주 고점 10% 안, 이 종목이 지난 60일 안에 엔진 신호(돌파·PP)를 낸 적 있음
        hi52 = (C >= H.rolling(252).max()*0.90).fillna(False).values
        recent = pd.DataFrame(S0s | PPv, index=idx).rolling(60, min_periods=1).max().shift(1).fillna(0).values.astype(bool)
        LEADER = (RSR >= 97).fillna(False).values & hi52 & recent
        TWT2 = TWT & LEADER; PB2 = PB & LEADER
        print('좁힌 3주 타이트', int(TWT2.sum()), ' 좁힌 21일선 되돌림', int(PB2.sum()), flush=True)
        TWT_, PB_ = TWT, PB
        def lead2(twt=False, pb=False):
            global TWT, PB
            TWT, PB = TWT2, PB2
            try: lead(twt, pb)
            finally: TWT, PB = TWT_, PB_

        # ===== 원칙별 숙련도: 책이 말한 효과가 나오나 =====
        def ride2(k, j):
            e = CV[k, j]; stop = max(np.nanmin(LV[k-9:k+1, j])*0.99, e*0.90); r0 = 1-stop/e; pk = e; cl = s5 = None; md = 0
            for t2 in range(k+1, min(k+500, NI)):
                l, c = LV[t2, j], CV[t2, j]
                if np.isnan(c): return CV[t2-1, j]/e-1, stop/e-1, cl, s5
                if l <= stop: return stop/e-1, 1-r0, cl, s5
                g = c/e-1; pk = max(pk, c); dc = c/CV[t2-1, j]-1
                if cl is None and g >= 0.5 and t2-k >= 20 and c/CV[t2-15, j]-1 >= 0.25 and dc >= md and dc > 0: cl = t2
                md = max(md, dc)
                if s5 is None and g >= 0.2 and c < M50V[t2, j] and VV_[t2, j] >= 1.5*V50[t2, j]: s5 = t2
                if g >= 3*r0: stop = max(stop, e)
                if g >= 0.2: stop = max(stop, pk*0.8)
            return CV[min(k+499, NI-1), j]/e-1, 1-r0, cl, s5
        ALLS = (S0s | PPv | CHEAT | IPOv | VCPB10 | TWT2) & (np.arange(NI)[:, None] >= START)
        ks, js = np.where(ALLS); RES = {}
        for k, j in zip(ks, js): RES[(k, j)] = ride2(k, j)
        def stat(M):
            r = np.array([RES[(k, j)][0] for k, j in zip(ks, js) if M[k, j]])
            if not len(r): return '없음'
            return f"{len(r):5d}번 승률 {np.mean(r>0)*100:3.0f}% 평균 {r.mean()*100:+5.1f}% 대박(+50%↑) {np.mean(r>=0.5)*100:4.1f}%"
        print('기준  모든 돌파            ', stat(S0s), flush=True)
        for nm, M in (('VCP 책대로', VCPB10), ('파워 플레이', PPv), ('치트 진입', CHEAT), ('새내기주 첫 박스', IPOv), ('대장주 3주 타이트', TWT2),
                      ('1~2번째 박스', S0s & (NBv <= 2)), ('4번째 박스↑', S0s & (NBv >= 4)), ('RS 선 신고가', S0s & RLv), ('Code 33', S0s & C33), ('실적 가속(E3)', S0s & E3s)):
            print(f'{nm:16s}', stat(M), flush=True)
        # 매도 원칙: 판 뒤 63일 주가
        def after(idxs):
            f = [CV[min(t2+63, NI-1), j]/CV[t2, j]-1 for (k, j), (_, _, *x) in idxs if True]
            return f
        cl = [(RES[(k, j)][2], j) for k, j in zip(ks, js) if RES[(k, j)][2] is not None]
        s5 = [(RES[(k, j)][3], j) for k, j in zip(ks, js) if RES[(k, j)][3] is not None]
        fw = lambda L: np.array([CV[min(t2+63, NI-1), j]/CV[t2, j]-1 for t2, j in L])
        base_fw = np.nanmean([CV[min(k+63, NI-1), j]/CV[k, j]-1 for k, j in zip(ks[::20], js[::20])])
        for nm, L in (('클라이맥스 매도', cl), ('50일선 이탈 매도', s5)):
            f = fw(L); print(f'{nm:16s} {len(f)}번, 판 뒤 3달 주가 평균 {np.nanmean(f)*100:+.1f}% (내린 비율 {np.mean(f<0)*100:.0f}%)', flush=True)
        # 시장 원칙: 그 날들 뒤 3달 S&P
        spf = np.array([SC_[min(k+63, NI-1)]/SC_[k]-1 for k in range(NI)])
        rng_ = np.arange(NI) >= START
        print(f'시장 평소              3달 뒤 S&P 평균 {np.mean(spf[rng_])*100:+.1f}%', flush=True)
        for nm, M in (('팔로스루 데이 뒤', FTD), ('분산일 압박', DPR), ('대장주 실패 많음', FAIL_MEH), ('지수 나쁜 장', BAD0b)):
            m = M & rng_; print(f'{nm:16s} 날 비율 {m.sum()/rng_.sum()*100:3.0f}%  3달 뒤 S&P 평균 {np.mean(spf[m])*100:+.1f}%', flush=True)

    print('준비 끝', flush=True)
    NOW = np.arange(NI)[:, None] >= START
    M200V = m200.values; OV = O.values

    # ---------- 1) VCP: 주봉으로, 앞선 상승 30%↑, 수축마다 거래량 줄어듦, 돌파 직전 거래량 마름 ----------
    wk = pd.Series(np.arange(NI), index=idx).groupby(idx.to_period('W-FRI')).agg(['min', 'max'])
    WI = np.zeros(NI, dtype=int)
    for w, (a, b) in enumerate(wk.values): WI[a:b+1] = w
    WH = H.groupby(idx.to_period('W-FRI')).max().values
    WL = Lo.groupby(idx.to_period('W-FRI')).min().values
    WV = V.groupby(idx.to_period('W-FRI')).sum().values
    def vcpw(k, j, first=0.35, last=0.10, rev=0.05, need_vol=True, need_dry=True, prior=0.3):
        w = WI[k]; a = max(0, w-65); hh = WH[a:w-2, j]
        if len(hh) < 3 or np.all(np.isnan(hh)): return False
        st = a + int(np.nanargmax(hh))
        if w - st < 3: return False
        pl = WL[max(0, st-26):st+1, j]
        if prior and (np.all(np.isnan(pl)) or WH[st, j] < np.nanmin(pl)*(1+prior)): return False
        h, l, v = WH[st:w, j], WL[st:w, j], WV[st:w, j]
        if np.isnan(h).any() or np.isnan(l).any(): return False
        cons = []; hi = h[0]; lo = l[0]; hi_i = 0; lo_i = 0; mode = 'down'
        for i in range(1, len(h)):
            if mode == 'down':
                if l[i] < lo: lo = l[i]; lo_i = i
                if h[i] >= lo*(1+rev) and lo < hi*(1-rev):
                    cons.append((hi_i, lo_i, 1-lo/hi)); mode = 'up'; hi = h[i]; hi_i = i
            else:
                if h[i] > hi: hi = h[i]; hi_i = i
                if l[i] <= hi*(1-rev): mode = 'down'; lo = l[i]; lo_i = i
        if mode == 'down':
            d0 = 1-lo/hi
            if d0 >= 0.02: cons.append((hi_i, lo_i, d0))
        if not (2 <= len(cons) <= 6): return False
        d = [c[2] for c in cons]
        if d[0] > first or d[-1] > last: return False
        if any(d[i+1] >= d[i] for i in range(len(d)-1)): return False
        if need_vol:
            vf = np.nanmean(v[cons[0][0]:cons[0][1]+1]); vl = np.nanmean(v[cons[-1][0]:max(cons[-1][1], cons[-1][0])+1])
            if not vl < vf: return False
        if need_dry and not (np.nanmin(VV_[k-10:k, j]) <= 0.6*V50[k-1, j]): return False
        return True
    ck, cj = np.where(CAND & NOW)
    def mk(**kw):
        M = np.zeros_like(CAND)
        for k, j in zip(ck, cj): M[k, j] = vcpw(k, j, **kw)
        return M
    VW = mk(); VW_nov = mk(need_vol=False, need_dry=False); VW_noprior = mk(prior=0); VW15 = mk(last=0.15)
    print('주봉 VCP', int(VW.sum()), ' 거래량 조건 뺌', int(VW_nov.sum()), ' 앞선 상승 조건 뺌', int(VW_noprior.sum()), ' 마지막 15%', int(VW15.sum()), flush=True)

    # ---------- 2) 치트: 쉼 동안 거래량 마름(50일 평균 70%↓) + 바닥에서 반등 중 ----------
    v5 = V.rolling(5).mean().shift(1).values
    lo60 = Lo.rolling(60).min().shift(1).values
    CHEAT2 = CHEAT & (np.nan_to_num(v5/V50) <= 0.7) & (np.nan_to_num(l5/lo60) >= 1.05)
    CHEAT3 = CHEAT & (np.nan_to_num(v5/V50) <= 0.7)
    CHEAT2[:START] = CHEAT3[:START] = False
    print('치트 새 정의', int(CHEAT2.sum()), ' 거래량 마름만', int(CHEAT3.sum()), flush=True)

    # 사는 원칙 결과 (같은 ride2)
    def stat2(M):
        kk, jj = np.where(M & NOW); r = []
        for k, j in zip(kk, jj):
            if (k, j) not in RES: RES[(k, j)] = ride2(k, j)
            r.append(RES[(k, j)][0])
        r = np.array(r)
        if not len(r): return '없음'
        return f"{len(r):5d}번 승률 {np.mean(r>0)*100:3.0f}% 평균 {r.mean()*100:+5.1f}% 대박(+50%↑) {np.mean(r>=0.5)*100:4.1f}%"
    print('기준 모든 돌파          ', stat2(S0s), flush=True)
    for nm, M in (('VCP 옛 정의(일봉)', VCPB10), ('VCP 주봉 책대로', VW), ('  └ 거래량 조건 빼면', VW_nov), ('  └ 앞선 상승 빼면', VW_noprior),
                  ('  └ 마지막 15%까지', VW15), ('  └ 주봉 VCP + RS 90', VW & RS90), ('치트 옛 정의', CHEAT), ('치트 새 정의', CHEAT2), ('치트 거래량 마름만', CHEAT3)):
        print(f'{nm:18s}', stat2(M), flush=True)

    # ---------- 3) 파는 원칙: 들고 있는 동안 처음 켜진 날 판다고 보고, 판 뒤 3달 주가 ----------
    up10 = (C > C.shift(1)).rolling(10).sum().values
    dchg = (C/C.shift(1)-1).values
    maxchg = pd.DataFrame(dchg, index=idx).rolling(60, min_periods=20).max().shift(1).values
    ext200 = CV/M200V
    gapup = OV >= H.shift(1).values*1.02
    CLX_book = (up10 >= 7) & (ext200 >= 1.7) & (dchg >= np.nan_to_num(maxchg)) & (dchg > 0)       # 오른 날 7/10, 200일선보다 70%↑, 이번 상승 중 가장 큰 하루
    CLX_gap = CLX_book & gapup                                                                  # + 소진 갭
    CLX_ext = (ext200 >= 2.0) & (up10 >= 7)
    below = CV < M50V
    heavy = VV_ >= 1.5*V50
    b3 = below & np.roll(below, 1, 0) & np.roll(below, 2, 0)
    hv3 = heavy | np.roll(heavy, 1, 0) | np.roll(heavy, 2, 0)
    S50_old = below & heavy
    S50_book = b3 & hv3                         # 큰 거래량으로 깨고 3일 안에 못 되찾음
    S50_book2 = b3 & hv3 & (np.roll(M50V, 0, 0) < np.roll(M50V, 5, 0))   # + 50일선 자체가 꺾임
    def first_sell(k, j, M, g_min):
        e = CV[k, j]; stop = max(np.nanmin(LV[k-9:k+1, j])*0.99, e*0.90); r0 = 1-stop/e; pk = e
        for t2 in range(k+1, min(k+500, NI)):
            l, c = LV[t2, j], CV[t2, j]
            if np.isnan(c) or l <= stop: return None
            g = c/e-1; pk = max(pk, c)
            if g >= g_min and M[t2, j]: return t2
            if g >= 3*r0: stop = max(stop, e)
            if g >= 0.2: stop = max(stop, pk*0.8)
        return None
    ks2, js2 = np.where(ALLS)
    sub = slice(None, None, 3)                 # 빠르게: 세 번에 하나
    KS, JS = ks2[sub], js2[sub]
    fwd = lambda t2, j: CV[min(t2+63, NI-1), j]/CV[t2, j]-1
    # 비교 기준: 같은 수익 구간(+20%↑)에서 아무 날이나 팔았을 때 뒤 3달
    rng = np.random.default_rng(0); bl = []
    for k, j in zip(KS[::5], JS[::5]):
        for t2 in range(k+1, min(k+250, NI)):
            if np.isnan(CV[t2, j]): break
            if CV[t2, j]/CV[k, j]-1 >= 0.2 and rng.random() < 0.05: bl.append(fwd(t2, j))
    print(f'비교: 수익 +20%↑ 구간 아무 날 판 뒤 3달 평균 {np.nanmean(bl)*100:+.1f}% (내린 비율 {np.mean(np.array(bl)<0)*100:.0f}%)', flush=True)
    for nm, M, g in (('클라이맥스 옛 정의', None, 0), ('클라이맥스 책대로', CLX_book, 0.25), ('  └ + 소진 갭', CLX_gap, 0.25), ('  └ 200일선 2배 + 7/10', CLX_ext, 0.25),
                     ('50일선 옛 정의', S50_old, 0.2), ('50일선 책대로(3일 못 되찾음)', S50_book, 0.2), ('  └ + 50일선 꺾임', S50_book2, 0.2)):
        if M is None:
            L = [(RES[(k, j)][2], j) for k, j in zip(KS, JS) if (k, j) in RES and RES[(k, j)][2] is not None]
        else:
            L = [(t2, j) for k, j in zip(KS, JS) if (t2 := first_sell(k, j, M, g)) is not None]
        f = np.array([fwd(t2, j) for t2, j in L])
        print(f'{nm:24s} {len(f):5d}번  판 뒤 3달 {np.nanmean(f)*100:+5.1f}% (내린 비율 {np.mean(f<0)*100:.0f}%)', flush=True)

    # ---------- 4) 분산일: SPY 대신 2,700종목 거래량 합 ----------
    AGV = np.nansum(VV_, axis=1); cnt = np.sum(~np.isnan(VV_), axis=1); AGV = AGV/np.maximum(cnt, 1)
    def dpr(vol, drop=0.002, need=5, exp=25):
        out = np.zeros(NI, dtype=bool); live = []
        for k in range(1, NI):
            live = [(d, c0) for d, c0 in live if k-d < exp and SC_[k] < c0*1.05]
            if SC_[k] < SC_[k-1]*(1-drop) and vol[k] > vol[k-1]: live.append((k, SC_[k]))
            out[k] = len(live) >= need
        return out
    DPR2 = dpr(AGV); DPR3 = dpr(AGV, need=6); DPR4 = dpr(AGV, drop=0.005, need=4)
    # ---------- 5) 대장주 실패: 지수는 아직 고점 근처인데 대장주 돌파가 깨짐 (책의 경고) ----------
    spy_hi = np.maximum.accumulate(np.nan_to_num(SC_))
    nearhi = SC_ >= pd.Series(SC_).rolling(252, min_periods=1).max().values*0.95
    FAIL2 = FAIL_MEH & nearhi
    FAIL3 = (FAILR >= 0.5) & nearhi
    print(f'시장 평소                  3달 뒤 S&P 평균 {np.mean(spf[rng_])*100:+.1f}%', flush=True)
    for nm, M in (('분산일 옛(SPY 거래량)', DPR), ('분산일 전체 종목 거래량', DPR2), ('  └ 6개↑', DPR3), ('  └ 0.5%↑ 하락 4개↑', DPR4),
                  ('대장주 실패 옛', FAIL_MEH), ('대장주 실패 + 지수 고점 근처', FAIL2), ('  └ 50%↑ 실패', FAIL3)):
        m = M & rng_
        print(f'{nm:24s} 날 비율 {m.sum()/rng_.sum()*100:3.0f}%  3달 뒤 S&P {np.mean(spf[m])*100:+.1f}%  (내린 비율 {np.mean(spf[m]<0)*100:.0f}%)', flush=True)
    print(f'  평소 내린 비율 {np.mean(spf[rng_]<0)*100:.0f}%', flush=True)
    import pickle as _p
    _p.dump(dict(VW=VW, CHEAT2=CHEAT2, CHEAT3=CHEAT3, CLX_book=CLX_book, CLX_gap=CLX_gap, S50_book=S50_book, S50_book2=S50_book2, DPR2=DPR2, DPR3=DPR3, DPR4=DPR4, FAIL2=FAIL2, FAIL3=FAIL3), open('prof2_masks.pkl', 'wb'))
    print('done')

print('준비 끝', flush=True)
# 1) 위험 대비(R): 번 돈 ÷ 처음 손절 폭
def rstat(M):
    kk, jj = np.where(M & NOW); r = []; rk = []
    for k, j in zip(kk, jj):
        if (k, j) not in RES: RES[(k, j)] = ride2(k, j)
        ret = RES[(k, j)][0]; e = CV[k, j]; risk = 1-max(np.nanmin(LV[k-9:k+1, j])*0.99, e*0.90)/e
        if risk and risk > 0: r.append(ret/risk); rk.append(risk)
    r = np.array(r)
    return f"{len(r):5d}번  손절 폭 평균 {np.mean(rk)*100:4.1f}%  거래당 {r.mean():+.2f}R  3R↑ 비율 {np.mean(r>=3)*100:4.1f}%"

# 미너비니 VCP: 마지막 수축이 아주 좁고(피벗 바로 아래), 거래량이 마르고, 손절 = 마지막 수축 저점
rng10 = (H.rolling(10).max().shift(1)/Lo.rolling(10).min().shift(1)-1).values
rng5 = (H.rolling(5).max().shift(1)/Lo.rolling(5).min().shift(1)-1).values
dry = np.nan_to_num(V.rolling(10).min().shift(1).values/V50) <= 0.6
for lim in (0.06, 0.08):
    globals()[f'VT{int(lim*100)}'] = (VW | VCPB10) & (np.nan_to_num(rng10, nan=9) <= lim) & dry
VT5 = CAND & (np.nan_to_num(rng5, nan=9) <= 0.05) & dry & (np.nan_to_num(rng10, nan=9) <= 0.10) & ((depth <= 0.35).fillna(False).values)
print('좁은 VCP 6%', int(VT6.sum()), ' 8%', int(VT8.sum()), ' 5일 5% 타이트(후보 중)', int((VT5&NOW).sum()), flush=True)

FM0, FB0 = FAIL_MEH.copy(), FAIL_BAD.copy()
FAIL_MEH, FAIL_BAD = FAIL2, FAIL2          # 대장주 실패 책대로는 기본으로
VT5n = VT5 & NOW
PR = {'파워 플레이': PPv, '치트': CHEAT2, '새내기주': IPOv, '실적 가속': E3s, 'Code 33': C33, '좁은 VCP': VT5n, '3주 타이트': TWT2, '첫 박스': (NBv <= 2), 'RS 95': (RSR >= 95).fillna(False).values}
SCORE = sum(M.astype(int) for M in PR.values())
ALLSIG = (S0s | PPv | CHEAT2 | IPOv | VT5n | TWT2) & NOW
for sc in range(0, 6):
    m = ALLSIG & (SCORE == sc) if sc < 5 else ALLSIG & (SCORE >= 5)
    print(f'겹침 {sc}{"↑" if sc==5 else ""}개', rstat(m), flush=True)
# 최근 성적으로 바뀌는 비중 (워크포워드: 63일 뒤 결과가 나온 신호만 씀)
F63R = np.full((NI, n), np.nan)
kk, jj = np.where(ALLSIG)
for k, j in zip(kk, jj):
    e = CV[k, j]; rsk = 1-max(np.nanmin(LV[k-9:k+1, j])*0.99, e*0.90)/e
    if k+63 < NI and rsk > 0: F63R[k, j] = (CV[k+63, j]/e-1)/rsk
def trail(M):
    x = np.where(M & ALLSIG, F63R, np.nan); s_ = np.nansum(x, 1); c_ = np.sum(~np.isnan(x), 1)
    S = pd.Series(s_).rolling(250, min_periods=50).sum().shift(63).values; Cn = pd.Series(c_).rolling(250, min_periods=50).sum().shift(63).values
    return S/np.maximum(Cn, 1), Cn
baseR, _ = trail(np.ones_like(ALLSIG))
HOT = np.zeros((NI, n), dtype=int)
for nm, M in PR.items():
    tr, cn = trail(M); hot = np.nan_to_num(tr - baseR) > 0.1
    hot &= np.nan_to_num(cn) >= 20
    print(f'  {nm:8s} 요즘 잘 맞는 날 비율 {hot[START:].mean()*100:3.0f}%', flush=True)
    HOT += (M & hot[:, None]).astype(int)
for sc in (0, 1, 2):
    m = ALLSIG & (HOT == sc) if sc < 2 else ALLSIG & (HOT >= 2)
    print(f'요즘 잘 맞는 원칙 {sc}{"↑" if sc==2 else ""}개', rstat(m), flush=True)
og6 = g6
def eng(sure=None, sr=0.035, sw=0.5, drop=None):
    global S0
    def g6w(*a, **k):
        global S0
        if drop is not None: S0 = S0 & ~drop
        if sure is not None: k.update(sure=sure, sr=sr, sw=sw)
        return og6(*a, **k)
    globals()['g6'] = g6w
    try: full(True, **B3)
    finally: globals()['g6'] = og6
# v2: 상승 초입(조정장 끝난 뒤 125거래일)의 치트·새내기주도 크게 사는 자리 (v1은 파워 플레이만)
V2_SURE = PPv | (((since <= 125) & ~BADc)[:, None] & (CHEAT2 | IPOv))

# ===== v3 (2026-12-01): 미너비니 원문대로 산 뒤 판단 =====
# 최대 6종목 · 보통 장에서 자리가 꽉 차면 +5% 이하 부진한 종목 팔고 A등급으로 · 조정장엔 새로 안 삼, 들어서는 날 손절선을 현재가 -5%로
# · 조정장 뒤엔 절반 크기 시험 매수(산 종목이 +10% 가거나 이익으로 끝나면 정상) · 실적 발표 전 쿠션(+10%) 없으면 비중 20% 이하 · 2R에서 절반 팔고 본전
import os as _os, pickle as _pk
EARNM = np.zeros((NI, n), bool); DTE = np.full((NI, n), 9999, np.int32)
if _os.path.exists('surp.pkl'):
    _SU = _pk.load(open('surp.pkl', 'rb')); _ix = np.array(idx, dtype='datetime64[ns]')
    for _j, _c in enumerate(C.columns):
        for _d in _SU.get(_c, []):
            _p = np.searchsorted(_ix, np.datetime64(_d[0]))
            if 1 <= _p < len(idx): EARNM[_p-1, _j] = True
    for _j in range(n):
        _nx = 9999
        for _k in range(NI-1, -1, -1):
            if EARNM[_k, _j]: _nx = _k+1
            DTE[_k, _j] = _nx-_k if _nx < 9999 else 9999
B3 = dict(B3, mp=6)
ROT, ROT_MAX, X_RAD, X_ROK, X_RBAD = 1, 0.05, 1, -9, 0.05
X_NOBAD = 1; X_PROG = 1; X_DEF = 1; X_ESZ = 0.20; V3_HALF = 2
def eng(sure=None, sr=0.035, sw=0.5, drop=None):
    global S0
    def g6w(*a, **k):
        global S0
        if drop is not None: S0 = S0 & ~drop
        if sure is not None: k.update(sure=sure, sr=sr, sw=sw)
        k.update(half=V3_HALF)
        return og6(*a, **k)
    STOPD.clear(); PK[0] = 1.0; PRB[0] = 0; PRB[1] = 0; CU_[0] = 0.0
    globals()['g6'] = g6w
    try: full(True, **B3)
    finally: globals()['g6'] = og6
