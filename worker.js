// 해기 상황판 데이터: public/ 안의 파일을 그대로 주고, .json은 앱에서 읽을 수 있게 열어 둔다
// /api/chart?s=NVDA : 추세 감별사 가상 매매용 일봉 1년치 (야후 파이낸스, 개인 연습용)
import {Forest, forest} from './forest.js';  // 뜨숩 (/tteu/ 뜨개 앱 마을)
export {Forest};
export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    if (url.pathname.startsWith('/api/forest/')) return forest(req, env);
    if (url.pathname === '/api/find') {
      const q = (url.searchParams.get('q') || '').trim().slice(0, 40);
      if (!q) return json({items: []});
      // 한 번 찾은 검색어는 30일 기억해 두고 바로 답함 (종목 이름은 잘 안 바뀜). 네이버가 막혀도 전에 찾은 건 나옴
      const fk = 'f:' + q.toLowerCase(), fh = {'Content-Type': 'application/json; charset=utf-8', 'Access-Control-Allow-Origin': '*', 'Cache-Control': 'public, max-age=21600'};
      { const v = await cget(fk); if (v) return new Response(v, {headers: fh}); }
      // 네이버 종목 찾기는 클라우드플레어에서 부르면 가끔 10초 넘게 답이 없음 (12/03 재 봄: 16번 중 3번은 두 번 다시 물어도 실패)
      // → 1.5초만 기다리고, 안 오면 둘을 같이 다시 보내 먼저 온 답을 씀. 그래도 안 오면 한 번 더 (다 합쳐 10초 안)
      const NV = 'https://ac.stock.naver.com/ac?q=' + encodeURIComponent(q) + '&target=stock,etf';
      const ask = ms => fetch(NV, {headers: {'user-agent': 'Mozilla/5.0'}, signal: AbortSignal.timeout(ms)}).then(r => { if (!r.ok) throw new Error('http ' + r.status); return r.json(); });
      try {
        let d = null;
        for (const plan of [[1500], [3000, 3000], [4000, 4000]]) { try { d = await Promise.any(plan.map(ask)); break; } catch (e) { await new Promise(r => setTimeout(r, 400)); } }
        if (!d) return json({items: [], error: 'find'});
        // 미국·한국 상장 종목·ETF만: 일본·홍콩 등은 앱이 가격을 못 읽어서(야후 기호가 다름) 눌러도 '못 불러옴'이 됨 → 결과에서 뺌 (12/03)
        const items = (d.items || []).filter(x => x.nationCode === 'KOR' || x.nationCode === 'USA').map(x => {
          const kr = x.nationCode === 'KOR';
          const s = kr ? x.code + (x.typeCode === 'KOSDAQ' ? '.KQ' : '.KS') : String(x.code || '').replace('.', '-');
          return {s, name: x.name, mkt: x.typeName || x.typeCode || ''};
        }).filter(x => /^[A-Z0-9.\-]{1,12}$/.test(x.s)).slice(0, 6);
        if (!items.length) return json({items});
        const body = JSON.stringify({items});
        cput(fk, body, 30 * 86400, ctx);
        return new Response(body, {headers: fh});
      } catch (e) { return json({items: [], error: 'find'}); }
    }
    if (url.pathname === '/api/ver') return json({v: 'kv4', kv: !!env.TT, kis: !!(env.KIS_APPKEY && env.KIS_CODE)});
    // /api/cj?id= : Claude가 읽는 일지 사본 (2026-12-05). 앱이 해기 맥의 공개 열쇠로 잠가 올림 → 서버는 못 읽음. GET은 잠긴 글자 목록만, 90일 지나면 사라짐
    if (url.pathname === '/api/cj') {
      if (req.method === 'GET') {
        const out = []; let cur;
        do { const r = await env.TT.list({prefix: 'cj:', cursor: cur}); for (const key of r.keys) { const v = await env.TT.get(key.name); if (v) out.push(JSON.parse(v)); } cur = r.list_complete ? null : r.cursor; } while (cur);
        return new Response(JSON.stringify(out), {headers: {'content-type': 'application/json', 'cache-control': 'no-store'}});
      }
      const id = url.searchParams.get('id') || '';
      if (!/^[0-9a-f]{18}$/.test(id)) return json({error: 'id'}, 400);
      if (req.method === 'DELETE') { await env.TT.delete('cj:' + id); return json({ok: true}); }
      if (req.method === 'PUT') {
        const body = await req.text();
        if (body.length > 1500000) return json({error: 'too big'}, 413);
        let d; try { d = JSON.parse(body); } catch (e) { return json({error: 'bad json'}, 400); }
        if (!d || d.v !== 1 || typeof d.ek !== 'string' || typeof d.iv !== 'string' || typeof d.ct !== 'string') return json({error: 'shape'}, 400);
        const ts = Date.now();
        await env.TT.put('cj:' + id, JSON.stringify({id, ts, ek: d.ek.slice(0, 1024), iv: d.iv.slice(0, 64), ct: d.ct}), {expirationTtl: 90 * 86400});
        return json({ok: true, ts});
      }
      return json({error: 'method'}, 405);
    }
    // /api/list?k=개인코드 : 관심·내 주식 목록 저장/불러오기 (코드 = 열쇠, 코드는 해시로만 저장)
    if (url.pathname === '/api/list') {
      const k = url.searchParams.get('k') || '';
      if (!/^[A-Za-z0-9가-힣_-]{6,40}$/.test(k)) return json({error: 'code: 6~40자 (한글·영문·숫자)'}, 400);
      const h = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode('tt:' + k)))].map(b => b.toString(16).padStart(2, '0')).join('');
      if (req.method === 'GET') { const v = await env.TT.get('l:' + h); return new Response(v || '{}', {headers: {'content-type': 'application/json', 'cache-control': 'no-store'}}); }
      if (req.method === 'PUT') {
        const body = await req.text();
        if (body.length > 3000000) return json({error: 'too big'}, 413);
        let d; try { d = JSON.parse(body); } catch (e) { return json({error: 'bad json'}, 400); }
        // 암호화 백업(v2): 앱이 잠근 글자만 받아 둔다. 서버는 내용을 모른다.
        if (d && d.v === 2 && typeof d.ct === 'string' && typeof d.iv === 'string') { const ts = Date.now(); await env.TT.put('l:' + h, JSON.stringify({v: 2, ts, iv: d.iv.slice(0, 64), ct: d.ct})); return json({ok: true, ts}); }
        if (body.length > 400000) return json({error: 'too big'}, 413);
        const obj = x => x && typeof x === 'object' && !Array.isArray(x) ? x : null;
        const clean = {ts: Date.now(), watch: Array.isArray(d.watch) ? d.watch.slice(0, 200) : [], mine: Array.isArray(d.mine) ? d.mine.slice(0, 100) : [],
          prog: obj(d.prog), paper: obj(d.paper), acct: obj(d.acct), bowl: Array.isArray(d.bowl) ? d.bowl.slice(0, 100) : [], closed: Array.isArray(d.closed) ? d.closed.slice(0, 300) : [], review: Array.isArray(d.review) ? d.review.slice(0, 100) : [], start: obj(d.start), pension: Array.isArray(d.pension) ? d.pension.slice(0, 50) : []};
        await env.TT.put('l:' + h, JSON.stringify(clean));
        return json({ok: true, ts: clean.ts});
      }
      return json({error: 'method'}, 405);
    }
    // /api/kis/holdings?k=코드 : 한국투자증권 해외주식 잔고 (조회 전용, 주문 없음)
    // 키는 클라우드플레어 비밀값(KIS_APPKEY·KIS_APPSECRET·KIS_CANO·KIS_ACNT·KIS_CODE, 모의투자면 KIS_MOCK=1)에만 둔다.
    if (url.pathname === '/api/kis/holdings') {
      if (!env.KIS_APPKEY || !env.KIS_APPSECRET || !env.KIS_CANO || !env.KIS_CODE) return json({error: 'setup', need: ['KIS_APPKEY', 'KIS_APPSECRET', 'KIS_CANO', 'KIS_ACNT', 'KIS_CODE'].filter(k => !env[k])}, 400);
      if ((url.searchParams.get('k') || '') !== env.KIS_CODE) return json({error: 'code'}, 403);
      const mock = env.KIS_MOCK === '1', base = mock ? 'https://openapivts.koreainvestment.com:29443' : 'https://openapi.koreainvestment.com:9443';
      // 접근 토큰: 하루짜리라 KV에 저장해두고 다시 쓴다 (자주 새로 받으면 막힘)
      let tok = null; try { tok = JSON.parse((await env.TT.get('kis:tok')) || 'null'); } catch (e) {}
      if (!tok || tok.exp < Date.now() + 600000) {
        const r = await fetch(base + '/oauth2/tokenP', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({grant_type: 'client_credentials', appkey: env.KIS_APPKEY, appsecret: env.KIS_APPSECRET})});
        const d = await r.json().catch(() => ({}));
        if (!d.access_token) return json({error: 'token', msg: d.error_description || d.msg1 || ('http ' + r.status)}, 502);
        tok = {t: d.access_token, exp: Date.now() + ((+d.expires_in || 86400) * 1000)};
        await env.TT.put('kis:tok', JSON.stringify(tok), {expirationTtl: Math.max(60, Math.floor((+d.expires_in || 86400) - 60))});
      }
      const exch = mock ? ['NASD', 'NYSE', 'AMEX'] : ['NASD'];  // 실전은 NASD = 미국 전체
      const seen = new Map(), num = x => +String(x ?? '').replace(/,/g, '') || 0;
      for (const ex of exch) {
        const q = new URLSearchParams({CANO: env.KIS_CANO, ACNT_PRDT_CD: env.KIS_ACNT || '01', OVRS_EXCG_CD: ex, TR_CRCY_CD: 'USD', CTX_AREA_FK200: '', CTX_AREA_NK200: ''});
        const r = await fetch(base + '/uapi/overseas-stock/v1/trading/inquire-balance?' + q, {headers: {'content-type': 'application/json; charset=utf-8', authorization: 'Bearer ' + tok.t, appkey: env.KIS_APPKEY, appsecret: env.KIS_APPSECRET, tr_id: mock ? 'VTTS3012R' : 'TTTS3012R', custtype: 'P'}});
        const d = await r.json().catch(() => ({}));
        if (d.rt_cd && d.rt_cd !== '0') return json({error: 'balance', msg: d.msg1 || d.msg_cd}, 502);
        for (const o of (d.output1 || [])) {
          const sym = String(o.ovrs_pdno || o.pdno || '').trim().toUpperCase(), qty = num(o.ovrs_cblc_qty ?? o.cblc_qty13 ?? o.ord_psbl_qty);
          if (!sym || qty <= 0) continue;
          seen.set(sym, {s: sym, name: o.ovrs_item_name || o.prdt_name || sym, qty, cost: num(o.pchs_avg_pric ?? o.avg_unpr3), price: num(o.now_pric2 ?? o.ovrs_now_pric1), pnl: num(o.evlu_pfls_rt) / 100});
        }
      }
      return new Response(JSON.stringify({ok: true, mock, at: new Date().toISOString(), holdings: [...seen.values()]}), {headers: {'content-type': 'application/json', 'cache-control': 'no-store'}});
    }
    // /api/track : 모든 목록에 든 종목 코드만 (매일 스캔 봇이 날짜 기록을 남길 종목)
    if (url.pathname === '/api/track') {
      const set = new Set(); let cur;
      do { const r = await env.TT.list({prefix: 'l:', cursor: cur}); for (const key of r.keys) { const v = JSON.parse((await env.TT.get(key.name)) || '{}');
          for (const x of [...(v.watch || []), ...(v.mine || [])]) if (x && /^[A-Z.\-]{1,8}$/.test(x.s || '')) set.add(x.s); } cur = r.list_complete ? null : r.cursor; } while (cur);
      return json({tickers: [...set].sort()});
    }
    // /api/stops (POST) : 안드로이드 앱의 손절선·살 값 알림 (2026-12-11 해기 "손절도달알림 만들어줘", 12/12 "살값 알림"). 판단은 아래 stopsCheck
    if (url.pathname === '/api/stops') {
      if (req.method !== 'POST') return json({error: 'method'}, 405);
      let d; try { d = JSON.parse((await req.text()).slice(0, 30000)); } catch (e) { return json({error: 'bad json'}, 400); }
      return json(await stopsCheck(d, env, ctx));
    }
    if (url.pathname === '/api/chart') {
      const s = (url.searchParams.get('s') || '').toUpperCase();
      if (!/^[A-Z0-9.\-^=]{1,12}$/.test(s)) return json({error: 'bad symbol'}, 400);
      // 30분 봉 (2026-12-05 해기 "시작 30분 뒤 살 수도 있고"): Claude 계좌가 '30분 뒤 산다'고 한 주문을 그 장 첫 30분 봉 종가로 채움.
      //   gmt = 거래소 시간 차(초) → 앱이 막대 날짜를 거래소 날짜로 셈. 실적 발표일은 안 찾음
      if (url.searchParams.get('i') === '30m') {
        const c30 = caches.default, k30 = new Request(`https://cache.local/chart30/${s}`), h30 = await c30.match(k30); if (h30) return h30;
        const r = await fetch(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(s)}?range=1mo&interval=30m`, {headers: {'User-Agent': 'Mozilla/5.0'}});
        if (!r.ok) return json({error: 'upstream ' + r.status}, 502);
        const d = await r.json(), res0 = d.chart && d.chart.result && d.chart.result[0];
        if (!res0) return json({error: 'no data'}, 404);
        const q = res0.indicators.quote[0], t = res0.timestamp || [], bars = [];
        for (let i = 0; i < t.length; i++) { if (q.close[i] == null || q.open[i] == null) continue;
          bars.push([t[i], +q.open[i].toFixed(4), +q.high[i].toFixed(4), +q.low[i].toFixed(4), +q.close[i].toFixed(4), q.volume[i] || 0]); }
        const out = json({s, i: '30m', gmt: res0.meta.gmtoffset || 0, cur: res0.meta.currency, bars});
        out.headers.set('Cache-Control', 'public, max-age=600'); ctx.waitUntil(c30.put(k30, out.clone())); return out;
      }
      return chartDaily(s, env, ctx);
    }
    const res = await env.ASSETS.fetch(req);
    if (url.pathname.endsWith('.json')) {
      const h = new Headers(res.headers);
      h.set('Access-Control-Allow-Origin', '*');
      h.set('Cache-Control', 'no-cache');
      return new Response(res.body, {status: res.status, headers: h});
    }
    return res;
  },
};
// 손절선 알림 (2026-12-11 해기 "손절도달알림 만들어줘") + 살 값 알림 (2026-12-12 해기 "살값 알림")
//   전에는 안드로이드 앱이 30분마다 '느슨한' 알람으로 /api/chart의 지금 값만 봐서, 폰이 잠든 밤(미국 장)에는 몇 시간씩 밀리거나 빠졌고
//   장중에 손절선에 닿았다 올라온 날은 놓쳤음. 이제 앱(StopWatch.kt)은 정확한 알람으로 깨어 {list, st}를 보내고,
//   여기서 준 알림 글(notes)을 띄우고, 다음에 깰 시각(next)을 지키기만 함. 판단·글·시간표를 여기 두어 규칙을 고칠 때 앱을 다시 안 깔아도 됨.
//   list = 보유 종목 {s, stop, name} + 관심 종목 {s, piv, name} (stop이 있으면 손절선, 없고 piv가 있으면 살 값)
//   알림 글 (12/12 해기 "잘 안 보여 얼마인지 종목이 뭔지 사야 하는 건지 파는 건지"): 제목 = 누구 것 · 할 일 · 종목, 첫 줄 = 지금 값 · 기준 값, 그 아래 = 까닭
//   손절선: 닿음 = 그날 정규장 저가 ≤ 손절선 (내 주식 탭 '팔기'와 같은 잣대. 책은 정규장 값이라 장전·장후 값은 안 봄)
//     근접 = 지금 값이 손절선 3% 안. 같은 손절선으로는 처음 닿을 때 한 번(손절선 아래에 계속 있어도 다시 안 울림),
//     3% 위로 올라갔다 다시 닿으면 또. 근접은 5% 위로 올라갔다 다시 오면 또. 상태(st: 종목|손절선 → 0 조용·1 근접 알림·2 닿음 알림)는 앱이 들고 다님, 서버는 저장 안 함
//     알리는 때 (2026-12-13 해기 "토 일요일 아침은 … 이런 알람 안 해도 되잖아" "주말 알람 디테일도 잘 해봐"): 그 종목의 장이 열린 날, 장 시작부터 마감 1시간 뒤까지,
//       그날 값이 왔을 때만(talkNow + 값의 날짜 = 거래소 오늘). 밤·주말·휴장일에는 앱을 열거나 손절선이 바뀌어 다시 물어도 알리지 않고 상태도 그대로 둠
//       → 다음 장이 열리면 그날 값으로 다시 봄. 전에는 토·일 아침에 앱을 열면 금요일 값으로 '손절 근접·팔기'가 다시 울릴 수 있었음
//     새 손절선(상태가 없는 종목|손절선)은 처음 본 날의 그때 저가를 같이 적어 둠(상태 '단계|날짜|저가'): 손절선을 올리기 전에 찍힌 저가로 '팔기'가 울리던 것을 막음.
//       그날은 그보다 낮은 저가가 새로 나오거나 지금 값이 손절선 아래일 때만 닿음. 날이 바뀌면 표식을 뗌
//   살 값: 정규장 시작 20분 뒤부터 마감 10분 뒤까지만 봄. 근접 = 살 값 아래 2% 안, 넘음 = 살 값 위 5% 안(5%를 넘으면 책은 쫓지 않아 안 알림).
//     넘었을 때 거래량이 이 속도로 마감하면 평소(50일 평균)의 1.4배 이상이면 '사는 자리', 아니면 '살 값 넘음'(거래량 약함).
//     같은 살 값으로는 단계마다 한 번. 살 값 아래 2% 밖으로 내려가면 넘음을, 5% 밖으로 내려가면 근접을 다시 알림. 상태(st: 종목|B|살 값 → '근접 알림|넘음 단계')
async function stopsCheck(d, env, ctx, now = Date.now()) {
  const raw = (Array.isArray(d && d.list) ? d.list : []).map(x => ({s: String((x && x.s) || '').toUpperCase(), stop: +(x && x.stop) || 0, piv: +(x && x.piv) || 0, name: String((x && x.name) || '').slice(0, 24)}))
    .filter(x => /^[A-Z0-9.\-]{1,12}$/.test(x.s));
  const list = raw.filter(x => x.stop > 0).slice(0, 40), buys = raw.filter(x => !(x.stop > 0) && x.piv > 0).slice(0, 30);
  const st0 = d && d.st && typeof d.st === 'object' && !Array.isArray(d.st) ? d.st : {}, st = {}, notes = [], items = [];
  const isKr = s => /\.K[SQ]$/.test(s), ask = s => Promise.race([quoteLite(s, env, ctx).catch(() => null), new Promise(r => setTimeout(() => r(null), 4500))]);
  const fmOf = kr => v => kr ? Math.round(v).toLocaleString('en-US') + '원' : '$' + (+v).toFixed(2);
  const tn = x => !x.name || x.name === x.s ? x.s : isKr(x.s) ? x.name : `${x.name}(${x.s})`;   // 제목의 종목: 이름(티커)
  await Promise.all(list.map(async x => {
    const kr = isKr(x.s), k = x.s + '|' + x.stop, raw = st0[k], o = String(raw == null ? '' : raw).split('|'), old = Math.max(0, Math.min(2, +o[0] || 0));
    const q = await ask(x.s);
    if (!q) { if (raw != null) st[k] = raw; items.push({s: x.s, stop: x.stop, err: 1}); return; }
    const fm = fmOf(kr);
    // 조용한 때(밤·주말·휴장일): 알리지 않고 상태도 그대로 둠 → 다음 장이 열리면 그날 값으로 다시 봄
    if (!talkNow(kr, now) || q.day !== mkt(kr, now).date) { if (raw != null) st[k] = raw; items.push({s: x.s, stop: x.stop, px: q.px, low: q.low, day: q.day, lv: old}); return; }
    // 이 손절선을 처음 본 날(bd)의 그때 저가(bl): 손절선을 정하기 전에 찍힌 저가는 닿은 게 아님
    let bd = o[1] || '', bl = +o[2] || 0; if (raw == null) { bd = q.day; bl = q.low; }
    const early = bd === q.day && q.low >= bl;
    const hit = (q.low <= x.stop && !early) || q.px <= x.stop, near = !hit && q.px <= x.stop * 1.03;
    let lv = old;
    if (hit) { if (lv < 2) notes.push({id: x.s, lv: 2, title: `내 주식 팔기 · ${tn(x)}`, body: `지금 ${fm(q.px)} · 손절선 ${fm(x.stop)} 닿음\n장중 저가 ${fm(q.low)}. 미너비니 규칙: 전량 팔아요.`}); lv = 2; }
    else if (near) { if (lv === 0) { notes.push({id: x.s, lv: 1, title: `내 주식 손절 근접 · ${tn(x)}`, body: `지금 ${fm(q.px)} · 손절선 ${fm(x.stop)}까지 ${((q.px / x.stop - 1) * 100).toFixed(1)}%\n스톱 주문이 걸려 있는지 확인해요.`}); lv = 1; } }
    else if (q.px > x.stop * 1.05) lv = 0;
    else if (lv === 2) lv = 1;   // 3~5% 위로 올라옴: 다시 닿으면 또 알림, 근접은 이미 알린 셈
    st[k] = bd === q.day ? lv + '|' + bd + '|' + bl : lv;
    items.push({s: x.s, stop: x.stop, px: q.px, low: q.low, day: q.day, lv});
  }));
  await Promise.all(buys.map(async x => {
    const kr = isKr(x.s), k = x.s + '|B|' + x.piv, o = String(st0[k] || '').split('|'), M = mkt(kr, now), open = kr ? 540 : 570;
    let nf = o[0] === '1' ? 1 : 0, ol = Math.max(0, Math.min(3, +o[1] || 0));
    const q = await ask(x.s);
    if (!q) { st[k] = nf + '|' + ol; items.push({s: x.s, piv: x.piv, b: 1, err: 1}); return; }
    const fm = fmOf(kr), r = q.px / x.piv, live = q.day === M.date && inSess(kr, now) && M.min >= open + 20;
    let pace = null;
    if (live && r > 1 && r <= 1.05) {
      pace = await paceOf(x.s, q, (M.min - open) / 390, kr, env, ctx).catch(() => null);
      const lv = pace != null && pace >= 1.4 ? 3 : 2;
      if (lv > ol) {
        const head = `지금 ${fm(q.px)} · 살 값 ${fm(x.piv)} 넘음 (+${((r - 1) * 100).toFixed(1)}%)\n`, bad = await mktBad(env) ? '\n지금은 조정장이라 두 계좌는 새로 안 사요.' : '';
        notes.push(lv === 3 ? {id: x.s, lv, title: `관심 사는 자리 · ${tn(x)}`, body: head + `거래량이 이 속도면 평소의 ${pace.toFixed(1)}배예요. 마감 때도 살 값 위면 사는 자리예요.` + bad}
          : {id: x.s, lv, title: `관심 살 값 넘음 · ${tn(x)}`, body: head + (pace == null ? '거래량은 못 받았어요. 평소의 1.4배 이상인지 직접 봐요.' : `거래량이 이 속도면 평소의 ${pace.toFixed(1)}배라 약해요. 1.4배가 돼야 진짜 돌파로 봐요.`) + bad});
        ol = lv;
      }
      nf = 1;
    } else if (live && r >= 0.98 && r <= 1) {
      if (!nf) { notes.push({id: x.s, lv: 1, title: `관심 살 값 근접 · ${tn(x)}`, body: `지금 ${fm(q.px)} · 살 값 ${fm(x.piv)}까지 ${((1 / r - 1) * 100).toFixed(1)}%\n넘는 걸 보고 사요. 넘는 날 거래량이 평소의 1.4배 이상인지 봐요.`}); nf = 1; }
    } else if (r < 0.98) { ol = 0; if (r < 0.95) nf = 0; }
    st[k] = nf + '|' + ol;
    items.push({s: x.s, piv: x.piv, b: 1, px: q.px, day: q.day, lv: ol, pace: pace == null ? undefined : +pace.toFixed(2)});
  }));
  // 다음 확인: 보는 종목의 장(마감 뒤 10분까지)이 열려 있으면 10분 뒤, 아니면 다음 장 시작 1분 뒤 (휴장일은 건너뜀)
  const ks = [...new Set([...list, ...buys].map(x => isKr(x.s)))];
  const next = !ks.length ? 0 : ks.some(kr => inSess(kr, now)) ? now + 600e3 : Math.min(...ks.map(kr => nextOpen(kr, now))) + 60e3;
  return {v: 1, at: now, next, notes, st, items};
}
// 오늘 거래량이 이 속도로 마감하면 평소(오늘을 뺀 50일 평균)의 몇 배인가. frac = 정규장이 지난 비율(처음 8%는 8%로 봄: 시작 직후 몰리는 거래량을 부풀리지 않게)
async function paceOf(s, q, frac, kr, env, ctx) {
  const r = await chartDaily(s, env, ctx); if (!r.ok) return null;
  const B = (await r.json()).bars || [], n = B.length && barDay(B[B.length - 1][0], kr) >= q.day ? B.length - 1 : B.length;
  if (n < 50) return null;
  let sum = 0; for (let i = n - 50; i < n; i++) sum += B[i][5];
  const vol = q.v > 0 ? q.v : n < B.length ? B[n][5] : 0;
  return sum > 0 && vol > 0 ? vol / Math.max(0.08, Math.min(1, frac)) / (sum / 50) : null;
}
// 시장이 조정장인가 (아침 스캔 agrade.json의 mk.bad). 10분 기억
let MKB = null;
async function mktBad(env) {
  if (MKB && Date.now() - MKB.t < 600e3) return MKB.v;
  let v = false; try { const j = await (await env.ASSETS.fetch(new Request('https://assets.local/trend/agrade.json'))).json(); v = !!(j.mk && j.mk.bad); } catch (e) {}
  MKB = {t: Date.now(), v}; return v;
}
// 거래소 현지 시각: 한국 +9, 미국 동부(서머타임 따라 -4/-5)
let ETF = null;
function etOff(ms) { try { ETF = ETF || new Intl.DateTimeFormat('en-US', {timeZone: 'America/New_York', timeZoneName: 'shortOffset'}); const p = ETF.formatToParts(new Date(ms)).find(x => x.type === 'timeZoneName'), m = /GMT([+-]\d+)/.exec((p && p.value) || ''); return m ? +m[1] : -5; } catch (e) { return -5; } }
function mkt(kr, ms) { const off = kr ? 9 : etOff(ms), t = new Date(ms + off * 3600e3); return {dow: t.getUTCDay(), min: t.getUTCHours() * 60 + t.getUTCMinutes(), date: t.toISOString().slice(0, 10)}; }
// 정규장 + 마감 뒤 10분(마지막 값까지): 한국 09:00~15:40, 미국 09:30~16:10 (현지, 월~금)
// 휴장일: 목록의 원본은 public/trend/holidays.json, 앱(index.html)과 셋이 같아야 올라감(scan/closed_day.py same)
const HOLD={"us":["2026-12-25","2027-01-01","2027-01-18","2027-02-15","2027-03-26","2027-05-31","2027-06-18","2027-07-05","2027-09-06","2027-11-25","2027-12-24"],"kr":["2026-12-25","2026-12-31","2027-01-01","2027-02-08","2027-02-09","2027-03-01","2027-05-03","2027-05-05","2027-05-13","2027-07-19","2027-08-16","2027-09-14","2027-09-15","2027-09-16","2027-10-04","2027-10-11","2027-12-27","2027-12-31"],"early":["2027-11-26"]};
const shut = (kr, date) => { const w = new Date(date + 'T00:00:00Z').getUTCDay(); return w < 1 || w > 5 || HOLD[kr ? 'kr' : 'us'].includes(date); };
const usEnd = date => HOLD.early.includes(date) ? 780 : 960;
function inSess(kr, ms) { const m = mkt(kr, ms); return !shut(kr, m.date) && (kr ? m.min >= 540 && m.min < 940 : m.min >= 570 && m.min < usEnd(m.date) + 10); }
// 손절선 알림을 보내는 때: 정규장 시작부터 마감 1시간 뒤까지 (한국 09:00~16:30, 미국 09:30~17:00 현지, 월~금). 마감 직후 확인이 한 번 빠져도 다시 물을 틈
function talkNow(kr, ms) { const m = mkt(kr, ms); return !shut(kr, m.date) && (kr ? m.min >= 540 && m.min < 990 : m.min >= 570 && m.min < usEnd(m.date) + 60); }
function nextOpen(kr, ms) {
  const o = kr ? 540 : 570, d0 = Date.parse(mkt(kr, ms).date + 'T00:00:00Z');
  for (let k = 0; k < 15; k++) { const day = d0 + k * 864e5; if (shut(kr, new Date(day).toISOString().slice(0, 10))) continue;
    const loc = day + o * 60e3, t = loc - (kr ? 9 : etOff(loc + 5 * 3600e3)) * 3600e3; if (t > ms) return t; }
  return ms + 864e5;
}
const barDay = (t, kr) => new Date((t + (kr ? 9 : -5) * 3600) * 1000).toISOString().slice(0, 10);
// 손절선·살 값 알림용 가벼운 지금 값 {day 거래소 날짜, low 그날 정규장 저가, px 지금 값, v 그날 거래량(네이버 값일 때만)}: 한국 = 네이버 국내,
//   미국 = 네이버 해외(나스닥 '.O', 뉴욕 등은 꼬리 없음 — 한 번 맞춘 꼬리는 30일 기억). 네이버가 안 되면 일봉(야후+네이버, 저장본)
async function quoteLite(s, env, ctx) {
  const kr = /^\d{6}\.K[SQ]$/.test(s);
  let q = null;
  if (kr) q = await nvNow(s.slice(0, 6));
  else if (/^[A-Z][A-Z\-]{0,6}$/.test(s)) {
    const ck = 'nvsuf:' + s, known = await cget(ck), base = s.replace('-', '.');
    for (const suf of known != null ? [known] : ['.O', '', '.K']) { const p = nvPick(await nvExt(base + suf, false)); if (p) { q = p; if (known == null) cput(ck, suf, 30 * 86400, ctx); break; } }
  }
  if (q) return {day: q.d, low: q.l, px: q.c, v: q.v};
  const r = await chartDaily(s, env, ctx); if (!r.ok) return null;
  const j = await r.json(), L = j.bars && j.bars[j.bars.length - 1];
  return L ? {day: barDay(L[0], kr), low: L[3], px: +j.price || L[4]} : null;
}
// 일봉 2년치 + 네이버 오늘 값·장 밖 값 (/api/chart). 손절선 알림도 네이버 값을 못 받으면 이걸 씀
async function chartDaily(s, env, ctx) {
  const cache = caches.default, key = new Request(`https://cache.local/chart3/${s}`);   // chart2: 2026-12-09 미국 빈 일봉 고친 뒤 옛 저장본(최대 2시간)을 안 쓰려고 이름을 바꿈
  let hit = await cache.match(key); if (hit) return hit;
  // 2026-12-03 빠르게: 전에는 야후(가격) → 나스닥(실적 발표일) → 나스닥(지난 발표일)을 차례로 기다려서 처음 여는 종목은 2~5.6초 걸렸음.
  //   ① 실적 발표일은 가격과 동시에 찾고, 한 번 찾은 날짜는 하루 동안 KV에 기억(earnOf) ② 환율·지수·한국 종목은 나스닥에 묻지 않음
  //   ③ 장이 닫혀 있으면 일봉이 안 바뀌니 다음 장이 열릴 때까지(최대 2시간) 저장본을 씀
  const t0 = Date.now(), earnP = earnOf(s, env, ctx), nvP = /^\d{6}\.K[SQ]$/.test(s) ? nvNow(s.slice(0, 6)) : null;
  const r = await fetch(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(s)}?range=2y&interval=1d`, {headers: {'User-Agent': 'Mozilla/5.0'}});
  if (!r.ok) return json({error: 'upstream ' + r.status}, 502);
  const d = await r.json(), res0 = d.chart && d.chart.result && d.chart.result[0];
  if (!res0) return json({error: 'no data'}, 404);
  const q = res0.indicators.quote[0], t = res0.timestamp || [], bars = [];
  for (let i = 0; i < t.length; i++) { if (q.close[i] == null || q.open[i] == null) continue;
    bars.push([t[i], +q.open[i].toFixed(4), +q.high[i].toFixed(4), +q.low[i].toFixed(4), +q.close[i].toFixed(4), q.volume[i] || 0]); }
  const usP = /^[A-Z][A-Z\-]{0,6}$/.test(s) && res0.meta.currency === 'USD' ? nvExt(s + (/^(NMS|NGM|NCM|NAS)/.test(res0.meta.exchangeName || '') ? '.O' : '')) : null;
  const tY = Date.now() - t0, E = await earnP, tE = Date.now() - t0, nv = nvBar(bars, nvP && await nvP), ux = usP ? await usP : null, nu = nvBar(bars, nvPick(ux), -5), ext = extOf(ux, bars) || (ux && !ux.overMarketPriceInfo && ux.marketStatus !== 'OPEN' ? await yhExt(s, bars) : null);
  const out = json({s, name: res0.meta.shortName || res0.meta.longName || s, cur: res0.meta.currency, price: nv ? nv.c : nu ? nu.c : res0.meta.regularMarketPrice, live: nv ? nv.t : undefined, earn: E.earn, earnEst: !!E.earnEst, earnWhy: E.earnWhy || null, ext: ext || undefined, bars});
  const ttl = usP && !ux ? Math.min(chartTtl(s), 10) : chartTtl(s);   // 네이버 값을 못 받았으면 10초만 기억
  out.headers.set('Cache-Control', 'public, max-age=' + ttl);
  out.headers.set('Server-Timing', `price;dur=${tY}, earn;dur=${tE};desc="${E.src || ''}"`);
  ctx.waitUntil(cache.put(key, out.clone()));
  return out;
}
// 가격 저장 시간(초): 장이 열려 있을 수 있는 시간에는 10분, 닫혀 있으면 다음 장이 열릴 때까지(최대 2시간). 환율은 늘 10분.
// 장 시간(넉넉히): 미국 월~금 13:25~21:30 UTC (서머타임·표준시 둘 다 덮음), 한국 월~금 08:55~15:45 KST
// 한국 종목의 지금 값 (네이버). 2026-12-09 해기 "가격들이 오늘자가 아닌 것 같아서": 야후의 한국 시세는 20분쯤 늦어서,
//   9시에 장이 열려도 9시 20분까지 어제 종가가 보였고 장중에도 늘 20분 전 값이었음 → 오늘 막대를 네이버 값으로 채움. 네이버가 안 되면 야후 그대로
async function nvNow(code) {
  try { const r = await fetch('https://polling.finance.naver.com/api/realtime/domestic/stock/' + code, {headers: {'User-Agent': 'Mozilla/5.0'}, signal: typeof AbortSignal !== 'undefined' && AbortSignal.timeout ? AbortSignal.timeout(2500) : undefined}); if (!r.ok) return null;
    return nvPick(((await r.json()).datas || [])[0]); } catch (e) { return null; }
}
// 네이버 시세 한 줄 → {t 거래 시각, d 거래소 날짜, o·h·l·c·v}. 값이 어긋나면 null (한국·미국 같은 꼴)
function nvPick(x) {
  if (!x) return null; const n = v => +String(v == null ? '' : v).replace(/,/g, '');
  const o = {t: String(x.localTradedAt || ''), d: String(x.localTradedAt || '').slice(0, 10), o: n(x.openPrice), h: n(x.highPrice), l: n(x.lowPrice), c: n(x.closePrice), v: n(x.accumulatedTradingVolume) || 0};
  return /^\d{4}-\d\d-\d\d$/.test(o.d) && o.o > 0 && o.l > 0 && o.h >= o.l && o.c >= o.l && o.c <= o.h ? o : null;
}
// 야후 일봉 끝에 네이버의 오늘 값을 얹음: 같은 날 막대가 있으면 값을 바꾸고, 없으면(장이 막 열림) 새 막대를 붙임. 한국 일봉의 시각은 그날 09:00(한국) = 00:00 UTC
//   미국(tz -5): 2026-12-09 야후가 12/08 일봉을 빈 값(종가 null)으로 줘서 앱에 12/07 종가가 보였음 → 네이버 정규장 값으로 채움. 미국 일봉의 시각은 09:30(동부) = 14:30 UTC
function nvBar(bars, nv, tz = 9) {
  if (!nv || !bars.length) return null;
  const L = bars[bars.length - 1], ld = new Date((L[0] + tz * 3600) * 1000).toISOString().slice(0, 10), b = [0, nv.o, nv.h, nv.l, nv.c, nv.v];
  if (nv.d === ld) { for (let i = 1; i < 6; i++) L[i] = b[i]; return nv; }
  if (nv.d > ld && Math.abs(nv.c / L[4] - 1) <= 0.31) { b[0] = Date.parse(nv.d + (tz > 0 ? 'T00:00:00Z' : 'T14:30:00Z')) / 1000; bars.push(b); return nv; }   // 하루 ±30%를 넘으면 잘못 온 값으로 보고 안 씀
  return null;
}
// 미국 종목의 장전·장후 값 (네이버). 2026-12-09 해기 "종가 말고 지금 시간 가격으로 바꿀 수도 있어?" → "오키"(보기만):
//   화면 가격·수익률만 이 값으로 보여 주고, 손절·돌파·계좌 매매는 정규장 일봉 그대로(책은 정규장 값을 씀). 나스닥 종목은 '.O', 뉴욕 등은 그대로
async function nvExt(code, again = true) {   // 2026-12-09: 가끔 네이버가 응답을 못 줘 주간거래 값이 빠졌음 → 한 번 더 물음
  try { const r = await fetch('https://polling.finance.naver.com/api/realtime/worldstock/stock/' + code, {headers: {'User-Agent': 'Mozilla/5.0'}, signal: typeof AbortSignal !== 'undefined' && AbortSignal.timeout ? AbortSignal.timeout(2500) : undefined}); if (!r.ok) return again ? nvExt(code, false) : null;
    const x = ((await r.json()).datas || [])[0]; return x || (again ? nvExt(code, false) : null); } catch (e) { return again ? nvExt(code, false) : null; }
}
// 정규장이 닫혀 있고, 정규장 마감보다 뒤에 장전·장후·주간거래가 있으면 {p 값, k 장전/장후/주간거래, t 거래 시각(현지), on 지금 거래 중}.
// 주간거래 = 네이버 OVERNIGHT(미국 동부 20:00~04:00, 한국 낮). 2026-12-09 해기 "미국장도 현재 시간 주간장 가격" 정규장 종가와 ±50% 넘게 다르면 안 씀
function extOf(x, bars) {
  if (!x || !bars.length || x.marketStatus === 'OPEN') return null; const o = x.overMarketPriceInfo; if (!o) return null;
  const k = {PRE_MARKET: '장전', AFTER_MARKET: '장후', OVERNIGHT: '주간거래'}[o.tradingSessionType], p = +String(o.overPrice || '').replace(/,/g, ''), c = bars[bars.length - 1][4];
  if (!k || !(p > 0) || Math.abs(p / c - 1) > 0.5 || !(String(o.localTradedAt || '') > String(x.localTradedAt || ''))) return null;
  return {p, k, t: String(o.localTradedAt), on: o.overMarketStatus === 'OPEN'};
}
// 네이버가 장 밖 값을 아예 안 주는 종목: 야후 1분봉(장전·장후 포함)의 마지막 값.
// 야후에는 주간거래가 없어서 한국 낮에는 장후 마지막 값이 나옴. 정규장 안의 값이면 안 씀, 정규장 종가와 ±50% 넘게 다르면 안 씀
async function yhExt(s, bars) {
  try {
    const r = await fetch(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(s)}?range=1d&interval=1m&includePrePost=true`, {headers: {'User-Agent': 'Mozilla/5.0'}, signal: typeof AbortSignal !== 'undefined' && AbortSignal.timeout ? AbortSignal.timeout(2500) : undefined});
    if (!r.ok) return null;
    const x = (((await r.json()).chart || {}).result || [])[0];
    if (!x || !x.timestamp) return null;
    const T = x.timestamp, C = x.indicators.quote[0].close; let i = T.length - 1; while (i >= 0 && C[i] == null) i--; if (i < 0) return null;
    // 장전·장후는 거래 시각의 현지(뉴욕) 시간으로 가름: 밤(뉴욕 20시 뒤)에는 야후가 '다음 날' 장 시간을 줘서 그걸로 견주면 장후 값이 장전으로 나왔음
    const ts = T[i], lm = Math.floor(((((ts + (x.meta.gmtoffset != null ? x.meta.gmtoffset : -18000)) % 86400) + 86400) % 86400) / 60), k = lm >= 960 ? '장후' : lm < 570 ? '장전' : null, p = +C[i].toFixed(4), c = bars[bars.length - 1][4];
    if (!k || !(p > 0) || Math.abs(p / c - 1) > 0.5 || ts <= bars[bars.length - 1][0]) return null;
    return {p, k, t: new Date(ts * 1000).toISOString(), on: Date.now() / 1000 - ts < 900, src: 'yahoo'};
  } catch (e) { return null; }
}
function chartTtl(s, now = Date.now()) {
  if (/=/.test(s)) return 600;
  const kr = /\.K[SQ]$|^\^K[SQ]/.test(s), us = !kr && !/\^/.test(s);
  // 미국 종목은 장전·장후·주간거래에도 1분만 기억: 일요일 20:00 ~ 금요일 20:00(미국 동부) 내내 거래가 이어짐. 지수는 정규장만
  const open = ms => { const d = new Date(ms + (kr ? 9 * 3600e3 : us ? -5 * 3600e3 : 0)), day = d.getUTCDay(), m = d.getUTCHours() * 60 + d.getUTCMinutes(); if (us) return day >= 1 && day <= 4 || day === 0 && m >= 1200 || day === 5 && m < 1200; return day >= 1 && day <= 5 && (kr ? m >= 535 && m <= 945 : m >= 805 && m <= 1290); };
  if (open(now)) return 60;   // 2026-12-08 해기 "실시간으로 보여주면 좋잖아 장중에": 장중에는 1분만 기억(전에는 10분). 앱이 겨루기를 1분마다 새로 받음
  for (let k = 1; k <= 24; k++) if (open(now + k * 300e3)) return Math.max(300, k * 300);
  return 7200;
}
// 다음 실적 발표일 (나스닥). 한 번 찾은 날짜는 KV 'e:종목'에 기억해 하루 동안 그대로 씀.
// 하루가 지난 값은 일단 그걸로 답하고 뒤에서 새로 찾아 둠(다음 요청부터 새 값). 처음 보는 종목만 나스닥을 기다리고, 그것도 3.5초까지만.
// 2026-12-03 재 봄: 가격(야후)은 0.1~0.3초인데 나스닥은 한 번에 2~3.5초 → 예정일·지난 발표일 두 군데를 동시에 물음(전에는 차례로 물어 4~6초).
async function earnOf(s, env, ctx) {
  if (/[\^=]|\.K[SQ]$/.test(s)) return {earn: null, earnEst: false, earnWhy: null, src: 'skip'};   // 환율·지수·한국 종목: 나스닥에 자료가 없음
  const k = 'e:' + s, today = new Date().toISOString().slice(0, 10);
  let old = null; try { old = JSON.parse((await cget(k)) || 'null'); } catch (e) {}
  if (old && old.earn && old.earn < today) old = null;   // 기억해 둔 날짜가 이미 지났으면 새로 찾음
  const find = async () => {
    const H = {headers: {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}, cf: {cacheTtl: 21600}};
    const ask = async u => { try { const r = await fetch(u, {...H, signal: AbortSignal.timeout(3500)}); return {st: r.status, j: r.ok ? await r.json() : null}; } catch (err) { return {st: 0, err: String(err).slice(0, 60)}; } };
    const [a, b] = await Promise.all([ask(`https://api.nasdaq.com/api/analyst/${encodeURIComponent(s)}/earnings-date`), ask(`https://api.nasdaq.com/api/company/${encodeURIComponent(s)}/earnings-surprise`)]);
    let earn = null, earnEst = false, earnWhy = null;
    const m = ((a.j && a.j.data && a.j.data.reportText) || '').match(/(\d{1,2})\/(\d{1,2})\/(\d{4})/);
    if (m) earn = `${m[3]}-${m[1].padStart(2, '0')}-${m[2].padStart(2, '0')}`;
    else {
      earnWhy = 'nasdaq ' + (a.st || a.err);
      // 예정일이 아직 없으면: 지난 발표일 + 91일로 어림(어림이라고 표시). 나스닥은 '11/4/2026'처럼 한 자리 날짜도 줌
      const row = b.j && b.j.data && b.j.data.earningsSurpriseTable && b.j.data.earningsSurpriseTable.rows && b.j.data.earningsSurpriseTable.rows[0];
      const m2 = row && String(row.dateReported || '').match(/(\d{1,2})\/(\d{1,2})\/(\d{4})/);
      if (m2) { const d0 = new Date(`${m2[3]}-${m2[1].padStart(2, '0')}-${m2[2].padStart(2, '0')}T00:00:00Z`); d0.setUTCDate(d0.getUTCDate() + 91); earn = d0.toISOString().slice(0, 10); earnEst = true; }
      else earnWhy += ' / surprise ' + (b.st || b.err);
    }
    // ok = 나스닥이 답은 했음(날짜가 없을 뿐: ETF 등). 답을 못 들었으면(시간 초과·오류) 곧 다시 물음
    const v = {earn, earnEst, earnWhy, ok: !!(a.j || b.j), t: Date.now()};
    // 찾았으면 이틀, 날짜가 없다는 답이면 6시간, 답을 못 들었으면 10분만 기억. 전에 찾아 둔 날짜가 있으면 못 찾은 값으로 덮지 않음
    if (earn || !(old && old.earn)) await cput(k, JSON.stringify(v), earn ? 2 * 86400 : v.ok ? 6 * 3600 : 600);
    return v;
  };
  if (old && old.t) {
    const age = Date.now() - old.t, keep = old.earn ? 20 * 3600e3 : old.ok ? 5 * 3600e3 : 300e3;
    if (age > keep) ctx.waitUntil(find().catch(() => {}));
    return {...old, src: 'kv'};
  }
  const v = await find();
  return {...v, src: 'net'};
}
// KV 대신 Cloudflare 캐시(무료·횟수 제한 없음)에 잠깐 기억하는 도우미. 2026-12-03 KV 무료 한도(쓰기 하루 1,000번) 50% 경고가 와서
// 실적 발표일·종목 찾기 기억을 KV에서 여기로 옮김. KV에는 관심·내 주식 저장(사라지면 안 되는 것)만 남김
const cacheKey = k => new Request('https://cache.local/kv/' + encodeURIComponent(k));
async function cget(k) { try { const r = await caches.default.match(cacheKey(k)); return r ? await r.text() : null; } catch (e) { return null; } }
function cput(k, body, sec, ctx) { try { const p = caches.default.put(cacheKey(k), new Response(body, {headers: {'Cache-Control': 'public, max-age=' + Math.max(60, Math.floor(sec))}})); if (ctx) ctx.waitUntil(p.catch(() => {})); return p.catch(() => {}); } catch (e) { return Promise.resolve(); } }
function json(o, status = 200) { return new Response(JSON.stringify(o), {status, headers: {'Content-Type': 'application/json; charset=utf-8', 'Access-Control-Allow-Origin': '*'}}); }
