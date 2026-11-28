// 해기 상황판 데이터: public/ 안의 파일을 그대로 주고, .json은 앱에서 읽을 수 있게 열어 둔다
// /api/chart?s=NVDA : 추세 감별사 가상 매매용 일봉 1년치 (야후 파이낸스, 개인 연습용)
export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    if (url.pathname === '/api/ver') return json({v: 'kv1', kv: !!env.TT});
    if (url.pathname === '/api/chart') {
      const s = (url.searchParams.get('s') || '').toUpperCase();
      if (!/^[A-Z0-9.\-^=]{1,12}$/.test(s)) return json({error: 'bad symbol'}, 400);
      const cache = caches.default, key = new Request(`https://cache.local/chart/${s}`);
      let hit = await cache.match(key); if (hit) return hit;
      const r = await fetch(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(s)}?range=2y&interval=1d`, {headers: {'User-Agent': 'Mozilla/5.0'}});
      if (!r.ok) return json({error: 'upstream ' + r.status}, 502);
      const d = await r.json(), res0 = d.chart && d.chart.result && d.chart.result[0];
      if (!res0) return json({error: 'no data'}, 404);
      const q = res0.indicators.quote[0], t = res0.timestamp || [], bars = [];
      for (let i = 0; i < t.length; i++) { if (q.close[i] == null || q.open[i] == null) continue;
        bars.push([t[i], +q.open[i].toFixed(4), +q.high[i].toFixed(4), +q.low[i].toFixed(4), +q.close[i].toFixed(4), q.volume[i] || 0]); }
      // next earnings date (Nasdaq, "expected" date); null when unknown
      let earn = null, earnWhy = null;
      try {
        const e = await fetch(`https://api.nasdaq.com/api/analyst/${encodeURIComponent(s)}/earnings-date`, {headers: {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}, cf: {cacheTtl: 21600}});
        const m = e.ok && ((await e.json()).data?.reportText || '').match(/(\d{2})\/(\d{2})\/(\d{4})/);
        if (m) earn = `${m[3]}-${m[1]}-${m[2]}`; else earnWhy = 'nasdaq ' + e.status;
      } catch (err) { earnWhy = String(err).slice(0, 60); }
      // no expected date yet: estimate from the last report + 91 days (marked as an estimate)
      let earnEst = false;
      if (!earn) try {
        const e2 = await fetch(`https://api.nasdaq.com/api/company/${encodeURIComponent(s)}/earnings-surprise`, {headers: {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}, cf: {cacheTtl: 21600}});
        const j2 = e2.ok ? await e2.json() : null, row = j2?.data?.earningsSurpriseTable?.rows?.[0];
        if (!row) earnWhy += ' / surprise ' + e2.status + ' ' + JSON.stringify(j2 || {}).slice(0, 80);
        const m2 = row && String(row.dateReported || '').match(/(\d{2})\/(\d{2})\/(\d{4})/);
        if (m2) { const d0 = new Date(`${m2[3]}-${m2[1]}-${m2[2]}T00:00:00Z`); d0.setUTCDate(d0.getUTCDate() + 91); earn = d0.toISOString().slice(0, 10); earnEst = true; }
      } catch (err) { earnWhy += ' / ' + String(err).slice(0, 60); }
      const out = json({s, name: res0.meta.shortName || res0.meta.longName || s, cur: res0.meta.currency, price: res0.meta.regularMarketPrice, earn, earnEst, earnWhy, bars});
      out.headers.set('Cache-Control', 'public, max-age=600');
      ctx.waitUntil(cache.put(key, out.clone()));
      return out;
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
function json(o, status = 200) { return new Response(JSON.stringify(o), {status, headers: {'Content-Type': 'application/json; charset=utf-8', 'Access-Control-Allow-Origin': '*'}}); }
