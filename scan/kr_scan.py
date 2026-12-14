# 한국 종목 훑기 (public/trend/agrade_kr.json) — 2026-12-14 해기 "국내도 훑는 거 만들어 볼래"
# 코스피·코스닥 종목에 미너비니 차트 기준을 그대로 돌린다. 규칙 결과표일 뿐, 매매 추천이 아니다.
#
# 미국 스캔(daily_scan.py → model_today.py)과 다른 점 — 앱에도 그대로 밝힘:
#   · 차트 기준만 본다. 회사 실적 등급(A·B)은 없다(미국은 SEC 분기 실적으로 매김. 한국 실적 자료는 아직 안 붙임)
#   · 15년 백테스트한 모델(model_bt.py)이 아니다. 모델이 '대장주 돌파'를 세는 차트 조건(daily_scan.py 6-3의 bk)을 그대로 쓴다
#   · 겨루기의 미너비니·Claude 계좌는 한국 종목을 사지 않는다(그물이 달라지면 비교가 안 됨)
#
# 차트 조건 (책의 추세 템플릿 8개 + 베이스·피벗):
#   추세 템플릿: 종가 > 150·200일선, 150 > 200, 200일선 한 달째 오름, 50 > 150·200, 종가 > 50일선, 1년 저점 +30%↑, 1년 고점 -25% 안
#   상대강도: 한국 종목 안에서 70 이상 (3·6·9·12달 수익률을 4:2:2:2로)
#   베이스: 최근 60일 깊이 35% 안, 최근 10일 폭 12% 안. 피벗 = 최근 30일 고가
#   돌파(brk): 오늘 종가가 피벗을 처음 넘고, 거래량이 50일 평균의 1.4배 이상, 피벗에서 5% 안
#   코앞(near): 피벗 아래 3% 안
#   자리 기다림(base): 추세 템플릿·상대강도는 통과했지만 베이스가 아직 넓거나 피벗에서 먼 종목 (RS 높은 순 40개)
import json, os, re, subprocess, sys, time, datetime, warnings
import numpy as np, pandas as pd, yfinance as yf
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'public', 'trend', 'agrade_kr.json')
MINCAP = 1000      # 시가총액 1,000억 원 이상 (3,000억으로 하면 620종목뿐이라 추세 통과가 35개 · 미너비니는 작은 회사를 더 봄)
MINVAL = 20e8      # 50일 평균 거래대금 20억 원 이상 (너무 안 팔리는 종목은 뺌)


def get(u):
    for _ in range(3):
        try:
            r = subprocess.run(['curl', '-s', '-m', '15', '-A', 'curl/8', u], capture_output=True, text=True)
            return json.loads(r.stdout)
        except Exception:
            time.sleep(1)
    return None


def num(v):
    try: return float(str(v).replace(',', ''))
    except Exception: return 0.0


# 1) 종목 목록: 네이버 증권 시가총액 목록(이름표 names_index.py와 같은 곳). 주식만, 우선주·스팩·리츠 빼고
def universe():
    U = {}
    for mk, suf in (('KOSPI', '.KS'), ('KOSDAQ', '.KQ')):
        page = 1
        while page <= 40:
            d = get('https://m.stock.naver.com/api/stocks/marketValue/%s?page=%d&pageSize=100' % (mk, page))
            st = (d or {}).get('stocks') or []
            if not st: break
            stop = False
            for o in st:
                cap = num(o.get('marketValue'))   # 억 원
                if cap < MINCAP: stop = True; continue
                code = (o.get('itemCode') or '').strip(); name = ' '.join((o.get('stockName') or '').split())
                if o.get('stockEndType') != 'stock' or not re.fullmatch(r'\d{5}0', code): continue   # ETF·ETN·우선주(끝자리 0 아님) 뺌
                if re.search(r'스팩|리츠$|인프라$|우B?$', name): continue
                if (o.get('tradeStopType') or {}).get('name') not in (None, 'TRADING'): continue
                U[code + suf] = dict(nm=name, cap=int(cap))
            if stop or page * 100 >= ((d or {}).get('totalCount') or 0): break   # 시가총액 큰 순이라 기준 아래가 나오면 끝
            page += 1
    return U


def dl(tickers, per='3y'):
    for _ in range(3):
        try: return yf.download(tickers, period=per, interval='1d', auto_adjust=True, group_by='ticker', threads=True, progress=False)
        except Exception as e: print('download retry', e); time.sleep(5)
    return None


def rs(c):
    r = lambda k: c[-1] / c[max(0, len(c) - 1 - k)] - 1
    return 0.4 * r(63) + 0.2 * r(126) + 0.2 * r(189) + 0.2 * r(252)


def main():
    U = universe(); print('universe', len(U))
    if len(U) < 300: print('too few, keep previous file'); sys.exit(1)
    frames = {}; syms = sorted(U)
    for i in range(0, len(syms), 200):
        part = syms[i:i + 200]; raw = dl(part)
        if raw is None: continue
        for s in part:
            try:
                d = raw[s].dropna()
                if len(d) >= 260 and float(d['Volume'].values[-1]) > 0: frames[s] = d
            except Exception: pass
    print('priced', len(frames))
    if len(frames) < 200: print('too few priced, keep previous file'); sys.exit(1)
    # 가장 많은 종목이 가진 마지막 날짜 = 오늘 자료. 그날 자료가 없는 종목(거래 정지 등)은 뺌
    last = pd.Series([d.index[-1] for d in frames.values()]).mode().iloc[0]
    frames = {s: d for s, d in frames.items() if d.index[-1] == last}
    asof = str(last.date())

    RSS = {s: rs(d['Close'].values) for s, d in frames.items()}
    order = sorted(RSS, key=lambda k: RSS[k]); RSR = {k: int(round(i / max(1, len(order) - 1) * 98 + 1)) for i, k in enumerate(order)}

    def prin(d_, H, Lw, C, V, L, rr):
        # daily_scan.py 6-3의 prin과 같은 원칙 이름표(차트로만 알 수 있는 것)
        out = []
        if rr >= 95: out.append('RS 95')
        try:
            m200 = pd.Series(C).rolling(200).mean().values; v5 = pd.Series(V).rolling(50).mean().values
            hp = pd.Series(H).rolling(30).max().shift(1).values; nb = 0
            for k in range(max(1, L - 500), L + 1):
                if not C[k] > m200[k]: nb = 0
                elif C[k] > hp[k] and C[k - 1] <= hp[k - 1] and V[k] >= 1.4 * v5[k - 1]: nb += 1
            if nb <= 2: out.append('첫 박스(%d번째)' % max(1, nb))
        except Exception: pass
        v50 = V[L - 50:L].mean()
        r5 = H[L - 5:L].max() / Lw[L - 5:L].min() - 1; r10 = H[L - 10:L].max() / Lw[L - 10:L].min() - 1
        dep = 1 - Lw[L - 59:L + 1].min() / H[L - 59:L + 1].max()
        if r5 <= 0.05 and r10 <= 0.10 and dep <= 0.35 and V[L - 10:L].min() <= 0.6 * v50: out.append('좁은 VCP')
        try:
            w = d_['Close'].resample('W-FRI').last().dropna().values[-4:-1]
            if len(w) == 3 and w.max() / w.min() - 1 <= 0.015 and rr >= 97 and C[L] >= 0.9 * H[L - 251:].max(): out.append('대장주 3주 타이트')
        except Exception: pass
        return out

    BK, NR, BS = [], [], []; BR = dict(n=0, a50=0, a200=0, t7=0, nh=0, nl=0); liq = 0
    for s, d in frames.items():
        try:
            H, Lw, C, V = d['High'].values, d['Low'].values, d['Close'].values, d['Volume'].values
            L = len(C) - 1; c = C[L]; cs = pd.Series(C)
            m50, m150, m200 = [cs.rolling(n).mean().values for n in (50, 150, 200)]
            tt = (c > m150[L] and c > m200[L] and m150[L] > m200[L] and m200[L] > m200[L - 21] and m50[L] > m150[L] and m50[L] > m200[L]
                  and c > m50[L] and c >= 1.3 * Lw[L - 251:].min() and c >= 0.75 * H[L - 251:].max())
            BR['n'] += 1; BR['a50'] += int(c > m50[L]); BR['a200'] += int(c > m200[L]); BR['t7'] += int(bool(tt))
            BR['nh'] += int(H[L] >= H[L - 251:L].max()); BR['nl'] += int(Lw[L] <= Lw[L - 251:L].min())
            if not tt: continue
            rr = RSR.get(s, 0)
            if rr < 70: continue
            v50 = V[L - 50:L].mean()
            if (C[L - 50:L] * V[L - 50:L]).mean() < MINVAL: liq += 1; continue
            piv = H[L - 30:L].max()
            depth = 1 - Lw[L - 59:L + 1].min() / H[L - 59:L + 1].max(); tight = 1 - Lw[L - 10:L].min() / H[L - 10:L].max()
            stop = max(Lw[L - 9:L + 1].min() * 0.99, c * 0.92)   # 최근 10일 저가 바로 아래, 멀어도 -8%
            pr = prin(d, H, Lw, C, V, L, rr)
            if depth > 0.35 or tight > 0.12 or c < piv * 0.97 or (c > piv and not (C[L - 1] <= piv and V[L] >= 1.4 * v50 and c <= piv * 1.05)):
                BS.append(dict(s=s, nm=U[s]['nm'], rs=int(rr), px=int(round(float(c))), piv=int(round(float(piv))), stop=int(round(float(stop))), pr=pr, cap=U[s]['cap'],
                               dist=round(float(c / piv - 1), 3), vol=round(float(V[L] / v50), 1), sg=[2, None],
                               why='RS %d · %s' % (rr, '베이스가 아직 넓어요' if depth > 0.35 or tight > 0.12 else '피벗 위로 올라가 있어요' if c > piv else '피벗까지 %.1f%%' % ((1 - c / piv) * 100))))
                continue
            row = dict(s=s, nm=U[s]['nm'], rs=int(rr), px=int(round(float(c))), piv=int(round(float(piv))), stop=int(round(float(stop))), pr=pr,
                       cap=U[s]['cap'], why='RS %d · %s' % (rr, ' · '.join(x.split('(')[0] for x in pr[:2]) if pr else '추세 조건 7개 통과'), sg=[2, None])   # 줄에 한 줄로 들게 짧게(자세한 건 pr에)
            if c > piv and C[L - 1] <= piv and V[L] >= 1.4 * v50 and c <= piv * 1.05:
                row['vol'] = round(float(V[L] / v50), 1); row['dist'] = round(float(c / piv - 1), 3); BK.append(row)
            elif piv * 0.97 <= c <= piv:
                row['dist'] = round(float(c / piv - 1), 3); row['vol'] = round(float(V[L] / v50), 1); NR.append(row)
        except Exception:
            pass
    BK.sort(key=lambda x: -x['rs']); NR.sort(key=lambda x: (-x['dist'], -x['rs'])); BS.sort(key=lambda x: -x['rs'])

    # 대장주 돌파 수(10일 합)와 최근 돌파가 버텼나 — daily_scan.py와 같은 셈
    BRD = None
    try:
        CC = pd.DataFrame({k: v['Close'] for k, v in frames.items()}); HH = pd.DataFrame({k: v['High'] for k, v in frames.items()})
        LL = pd.DataFrame({k: v['Low'] for k, v in frames.items()}); VV = pd.DataFrame({k: v['Volume'] for k, v in frames.items()})
        r_ = 0.4*CC.pct_change(63)+0.2*CC.pct_change(126)+0.2*CC.pct_change(189)+0.2*CC.pct_change(252); RR = r_.rank(axis=1, pct=True)*100
        a50, a150, a200 = CC.rolling(50).mean(), CC.rolling(150).mean(), CC.rolling(200).mean()
        tt_ = (CC>a150)&(CC>a200)&(a150>a200)&(a200>a200.shift(21))&(a50>a150)&(a50>a200)&(CC>a50)&(CC>=LL.rolling(252).min()*1.3)&(CC>=HH.rolling(252).max()*0.75)
        pv = HH.rolling(30).max().shift(1); v5 = VV.rolling(50).mean()
        bk = (CC>pv)&(CC.shift(1)<=pv.shift(1))&(VV>=1.4*v5)&(CC<=pv*1.05)
        dp = 1-LL.rolling(60).min()/HH.rolling(60).max(); tg = 1-LL.rolling(10).min().shift(1)/HH.rolling(10).max().shift(1)
        sig = tt_&bk&(RR>=70)&(dp<=0.35)&(tg<=0.12)
        n10 = sig.sum(axis=1).rolling(10).sum().dropna(); n10 = n10.iloc[252:] if len(n10) > 300 else n10
        BRD = dict(n=int(n10.iloc[-1]), q60=float(n10.quantile(0.6)), q20=float(n10.quantile(0.2)))
        BRD['good'] = bool(BRD['n'] >= BRD['q60']); BRD['bad'] = bool(BRD['n'] <= BRD['q20'])
        sg = sig.iloc[-21:-1]; lastc = CC.iloc[-1]; tot = fl = 0
        for dt, r in sg.iterrows():
            for j in r.index[r.values]:
                if pd.notna(lastc[j]) and pd.notna(CC.at[dt, j]): tot += 1; fl += int(lastc[j] < CC.at[dt, j] * 0.95)
        BRD['fail_n'], BRD['fail_r'] = tot, round(fl / tot, 2) if tot else 0
    except Exception as e:
        print('breadth failed:', e)

    # 지수: 코스피·코스닥의 추세와 팔로스루 데이(미국 스캔과 같은 셈: 고점에서 10%↑ 빠진 뒤 반등 4일째부터 +1.25%↑ · 거래량 전날보다 많음)
    IDX = {}
    raw = dl(['^KS11', '^KQ11'])
    for t, nm in (('^KS11', '코스피'), ('^KQ11', '코스닥')):
        try:
            d = raw[t].dropna(); c = d['Close']; v = c.values; L = len(v) - 1; vol = d['Volume'].values
            m50 = c.rolling(50).mean().values; m200 = c.rolling(200).mean().values
            o = dict(name=nm, last=round(float(v[L]), 2), r20=round(float(v[L] / v[L - 20] - 1), 4), a50=bool(v[L] > m50[L]), a200=bool(v[L] > m200[L]),
                     up50=bool(m50[L] > m50[L - 10]), off=round(float(v[L] / v[-252:].max() - 1), 4))
            hi = np.maximum.accumulate(v); st, low, lk, fl_, fd = 'none', None, None, None, None
            for k in range(1, len(v)):
                c_ = v[k]
                if st == 'none' and c_ < hi[k] * 0.9: st, low, lk = 'down', c_, k
                if st == 'down':
                    if c_ < low: low, lk = c_, k
                    elif k - lk >= 3 and c_ >= v[k - 1] * 1.0125 and vol[k] > vol[k - 1]: st, fl_, fd = 'ftd', low, str(d.index[k].date())
                if st == 'ftd':
                    if c_ < fl_: st, low, lk = 'down', c_, k
                    if c_ >= hi[k] * 0.98: st = 'none'
            o['ftd'] = st == 'ftd'; o['ftd_d'] = fd if st == 'ftd' else None; o['dn'] = st == 'down'
            IDX[t] = o
        except Exception as e:
            print('index failed', t, e)

    out = dict(asof=asof, made=datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC'), n=len(frames), cap=MINCAP, idx=IDX, brd=BRD,
               breadth=dict(n=BR['n'], a50=round(BR['a50'] / max(1, BR['n']), 3), a200=round(BR['a200'] / max(1, BR['n']), 3), t7=BR['t7'], nh=BR['nh'], nl=BR['nl']),
               brk=BK[:30], near=NR[:60], base=BS[:40], nbase=len(BS), rs={k: v for k, v in RSR.items() if v >= 50})   # rs: 앱 점검이 한국 종목의 상대강도 순위로 씀
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('kr scan', asof, 'n', len(frames), 't7', BR['t7'], 'brk', len(BK), 'near', len(NR), 'base', len(BS), 'illiquid', liq, 'brd', BRD and BRD['n'])


if __name__ == '__main__':
    main()
