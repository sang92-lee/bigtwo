# 물길 지도(public/trend/flows.json)에 걸린 미국·한국 종목의 가격과 수급을 매일 받아 flows_px.json으로 쓴다.
# 물길 이름·갈래·강도 판단은 사람이(Claude가 글을 읽고) 정하고, 이 파일은 숫자만 갱신한다.
# 상태: ride 물길 타는 중(50일선·200일선 위 + 한 달 오름 + 큰 거래량 상승일 ≥ 하락일) / turn 돌아서는 중(50일선 위 + 한 달 오름) / out 빠지는 중(50일선 아래 + 한 달 내림) / wait 그 사이
import json, os, sys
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
    try: dd = yf.download(ss, period='2y', interval='1d', auto_adjust=True, group_by='ticker', threads=True, progress=False)
    except Exception as e: print('download fail', mk, e); continue
    for s in ss:
        try: D[s] = dd[s].dropna(subset=['Close'])
        except Exception: pass
T = {}; last = {}
for s in syms:
    x = D.get(s)
    if x is None: continue
    if len(x) < 220: continue
    c, h, v = x['Close'], x['High'], x['Volume']; r = c.pct_change(); v50 = v.rolling(50).mean().shift(1)
    acc = int(((r >= 0.02) & (v >= 1.5*v50)).tail(50).sum()); dis = int(((r <= -0.02) & (v >= 1.5*v50)).tail(50).sum())
    px = float(c.iloc[-1]); r1m = float(px/c.iloc[-22]-1); r3m = float(px/c.iloc[-64]-1); off = float(px/h.tail(252).max()-1)
    a50 = bool(px > c.tail(50).mean()); a200 = bool(px > c.tail(200).mean())
    st = 'ride' if (a50 and a200 and r1m > 0 and acc >= dis) else 'turn' if (a50 and r1m > 0) else 'out' if (not a50 and r1m < 0) else 'wait'
    T[s] = dict(px=round(px, 2), r1m=round(r1m*100, 1), r3m=round(r3m*100, 1), off=round(off*100, 1), a50=a50, a200=a200, acc=acc, dis=dis, st=st)
    last[s] = str(x.index[-1].date())
def agg(names):
    xs = [T[TK[c]['s']] for c in names if c in TK and TK[c]['s'] in T]
    if not xs: return None
    return dict(n=len(xs), r1m=round(float(np.median([x['r1m'] for x in xs])), 1), ride=sum(x['st'] == 'ride' for x in xs), turn=sum(x['st'] == 'turn' for x in xs), out=sum(x['st'] == 'out' for x in xs),
                acc=sum(x['acc'] for x in xs), dis=sum(x['dis'] for x in xs))
FL = {}
for f in F['flows']:
    names = list(dict.fromkeys(list(f.get('big', [])) + [c for b in f['br'] for c in b['cos']]))
    FL[f['id']] = dict(all=agg(names), br={b['n']: agg(b['cos']) for b in f['br']})
us = [last[v['s']] for v in TK.values() if v['m'] == 'us' and v['s'] in last]; kr = [last[v['s']] for v in TK.values() if v['m'] == 'kr' and v['s'] in last]
out = dict(us=max(us) if us else None, kr=max(kr) if kr else None, t=T, f=FL)
json.dump(out, open(os.path.join(OUT, 'flows_px.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('flows_px', len(T), '/', len(syms), 'us', out['us'], 'kr', out['kr'], {k: (v['all'] or {}).get('ride') for k, v in FL.items()})
