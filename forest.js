// 뜨숲 서버: 뜨개신(/tteu/)에서 직접 이사 온 사람만 산다. 한 숲에 12집, 차면 다음 숲이 생긴다.
// 폰이 가진 비밀 글자(tok)가 열쇠이고, 서버에는 해시로만 남긴다. 계정(acct)은 아이디와 비밀번호로 폰에서 그 열쇠를 다시 만드는 방법이다.
// 자유롭게 쓰는 글은 이름(8자)과 작품 이름(16자)뿐. 선물은 정해진 것만 보낼 수 있다.
export const LOTS = 12, WORKS = 8, GIFTS = 5, DAY = 864e5, CAMPS = 6, SEAT_MS = 7e4;
const KINDS = 'hamster cat rabbit bear dog giraffe fox panda chick sheep penguin pig frog koala hog'.split(' ');
const WK = 'scarf hat mitten sock sweater vest bag blanket shawl toy coaster etc'.split(' ');
const BAD = /시발|씨발|병신|좆|보지|자지|섹스|새끼|지랄|느금|창녀|fuck|shit|sex|porn/i;
const HEX = /^#[0-9a-f]{6}$/i, ID = /^[a-z0-9]{10}$/;
const ACC = v => /^[a-z]{1,12}$/.test(v) ? v : '';
const DC = v => /^[0-9]{5}$/.test(v) ? v : '00000';
const text = (s, n) => String(s ?? '').replace(/[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2066-\u2069<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
const nice = (s, n, d) => { const t = text(s, n); return !t || BAD.test(t.replace(/\s/g, '')) ? d : t; };
const num = (v, m) => { v = Math.floor(+v); return v > 0 ? Math.min(v, m) : 0; };
// 그린 캐릭터는 정해진 모양의 글자만 받는다 (앱의 dDec과 같은 규칙)
export function okKind(k) {
  if (KINDS.includes(k)) return true;
  if (typeof k !== 'string' || k.length > 9000 || !/^d:b[0-9][1-9](?:[0-9a-z]{4}){4,}(?:\.[pf][0-9][1-9](?:[0-9a-z]{4})+)*$/.test(k)) return false;
  return k.split('.').length <= 80;
}
const out = (o, status = 200, h = {}) => new Response(JSON.stringify(o), {status, headers: {'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', ...h}});
const hash = async s => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode('tteu:' + s)))].map(b => b.toString(16).padStart(2, '0')).join('').slice(0, 40);
const newId = () => [...crypto.getRandomValues(new Uint8Array(10))].map(b => (b % 36).toString(36)).join('');

export class Forest {
  constructor(state) {
    this.state = state; this.st = state.storage; this.H = new Map(); this.key = new Map(); this.rate = new Map(); this.C = new Map();
    state.blockConcurrencyWhile(async () => {
      for (const v of (await this.st.list({prefix: 'h:'})).values()) { this.H.set(v.id, v); this.key.set(v.a, v.id); }
    });
  }
  // 같은 사람이 너무 자주 부르면 잠깐 막는다 (기억만 하고 저장하지 않는다)
  slow(k, max, ms) { const t = Date.now(); if (this.rate.size > 5000) this.rate.clear(); const r = (this.rate.get(k) || []).filter(x => t - x < ms); if (r.length >= max) return true; r.push(t); this.rate.set(k, r); return false; }
  save(h) { return this.st.put('h:' + h.id, h); }
  lots(f) { const u = new Set(); for (const h of this.H.values()) if (h.f === f) u.add(h.s); return [...Array(LOTS).keys()].filter(i => !u.has(i)); }
  // 옆집으로 부른 사람이 있으면 그 숲부터, 없으면 앞 숲부터 빈 터를 채운다
  place(near) {
    const g = near && this.H.get(near);
    if (g) { const e = this.lots(g.f); if (e.length) return {f: g.f, s: e.sort((a, b) => Math.abs(a - g.s) - Math.abs(b - g.s))[0]}; }
    const n = new Map(); for (const h of this.H.values()) n.set(h.f, (n.get(h.f) || 0) + 1);
    let f = 1; while ((n.get(f) || 0) >= LOTS) f++;
    return {f, s: this.lots(f)[0]};
  }
  works(a, old = []) {
    const o = [], seen = new Set();
    for (const w of Array.isArray(a) ? a.slice(0, WORKS) : []) {
      const i = String(w?.i || ''); if (!/^[a-z0-9]{4,20}$/.test(i) || seen.has(i)) continue; seen.add(i);
      const was = old.find(x => x.i === i);
      o.push({i, n: nice(w.n, 16, '뜨는 중인 것'), k: WK.includes(w.k) ? w.k : 'etc', c: HEX.test(w.c) ? w.c : '#AE3A5B', m: (Array.isArray(w.m) ? w.m : []).filter(c => HEX.test(c)).slice(0, 3), fz: w.fz ? 1 : 0,
        r: num(w.r, 99999), g: num(w.g, 99999), u: w.u === 'cm' ? 'cm' : '단', t: num(w.t, 4e7), d: w.d ? 1 : 0, y: nice(w.y, 20, ''), nd: nice(w.nd, 20, ''), ph: was?.ph || 0});
    }
    return o;
  }
  open(h, me) { return h && (!h.hid || h.id === me); }
  card(h, t) { return {id: h.id, s: h.s, n: h.n, k: h.k, c: h.c, cl: h.cl, ac: h.ac, o: h.o, dc: h.dc, on: h.on > t ? 1 : 0, rest: t - h.t > 45 * DAY ? 1 : 0, day: t - h.t < DAY ? 1 : 0, w: h.w.slice(0, 3).map(w => [w.k, w.c, /코바늘/.test(w.nd) ? 1 : 0]), nw: h.w.length}; }
  async who(req) { const k = req.headers.get('x-yarn') || ''; if (!/^[0-9a-f]{48}$/.test(k)) return {}; const a = await hash(k); return {a, h: this.H.get(this.key.get(a))}; }
  // 계정: 아이디마다 열쇠의 해시만 적어 둔다. 비밀번호는 폰에서 열쇠로 바뀌어 오므로 서버는 모른다
  async acct(req, d, a, me) {
    const id = String(d.id || '').normalize('NFC').toLowerCase(), k = String(d.k || ''), nw = d.m === 'new', ip = await hash(req.headers.get('cf-connecting-ip') || '');
    if (!/^[0-9a-z가-힣_]{2,12}$/.test(id) || !/^[0-9a-f]{48}$/.test(k)) return out({error: 'bad'}, 400);
    const u = await hash('id:' + id), na = await hash(k);
    if (this.slow((nw ? 'an' : 'ai') + ip, nw ? 20 : 30, 6e5) || (!nw && this.slow('au' + u, 12, 6e5))) return out({error: 'slow'}, 429);
    const was = await this.st.get('u:' + u);
    if (!nw) { if (!was || was.a !== na) return out({error: 'login'}, 401); return out({id: this.H.get(this.key.get(na))?.id || ''}); }
    if (was) return out({error: 'taken'}, 409); if (BAD.test(id)) return out({error: 'bad'}, 400);
    if (me && await this.st.get('k:' + a)) return out({error: 'has'}, 409);
    await this.st.put('u:' + u, {a: na, t: Date.now()}); await this.st.put('k:' + na, u);
    if (me) { this.key.delete(a); me.a = na; this.key.set(na, me.id); await this.save(me); }  // 쓰던 집을 계정에 잇는다
    return out({id: me?.id || ''});
  }
  // 기록 상자: 계정 주인만 넣고 꺼낸다. 다른 폰이 먼저 고쳤으면(v가 다르면) 거절해서 덮어쓰지 않게 한다
  async box(req, p, u, a, G) {
    const k = a && await this.st.get('k:' + a); if (!k) return out({error: 'login'}, 401);
    if (this.slow((G ? 'bg' : 'bp') + a, G ? 300 : 90, 6e4)) return out({error: 'slow'}, 429);
    const i = u.searchParams.get('i') || '', at = 'bf:' + k + ':' + i;
    if (p === 'blob') {
      if (!/^[A-Za-z0-9]{4,40}$/.test(i)) return out({error: 'bad'}, 400);
      if (G) { const b = await this.st.get(at); return b ? new Response(b, {headers: {'content-type': 'image/jpeg', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', 'content-security-policy': "default-src 'none'"}}) : out({error: 'none'}, 404); }
      const b = new Uint8Array(await req.arrayBuffer()); if (b.length > 500000) return out({error: 'big'}, 413); if (b.length < 100 || b[0] !== 0xff || b[1] !== 0xd8 || b[2] !== 0xff) return out({error: 'jpeg'}, 400);
      const l = await this.st.get('bi:' + k) || []; if (!l.includes(i)) { if (l.length >= 150) return out({error: 'full'}, 413); l.push(i); await this.st.put('bi:' + k, l); }
      await this.st.put(at, b); return out({ok: 1});
    }
    const was = await this.st.get('b:' + k), v = Math.floor(+u.searchParams.get('v')) || 0;
    if (G) return !was ? out({v: 0}) : was.v === v ? out({v, same: 1}) : out({v: was.v, s: new TextDecoder().decode(was.b)});
    if ((was?.v || 0) !== v) return out({error: 'old'}, 409);
    const b = new Uint8Array(await req.arrayBuffer()); if (b.length > 1200000) return out({error: 'big'}, 413);
    const s = new TextDecoder().decode(b); try { if (!Array.isArray(JSON.parse(s).s.projects)) throw 0; } catch (e) { return out({error: 'json'}, 400); }
    const nv = Math.max(Date.now(), v + 1); await this.st.put('b:' + k, {v: nv, b});
    const l = await this.st.get('bi:' + k) || [], keep = l.filter(x => s.includes('"' + x + '"')); if (keep.length !== l.length) { for (const x of l) if (!keep.includes(x)) await this.st.delete('bf:' + k + ':' + x); await this.st.put('bi:' + k, keep); }
    return out({v: nv});
  }
  // 지금 접속한 사람: 자리는 저장하지 않고 이어진 동안만 들고 있다. 가까이 있는 사람에게만 보낸다
  socks() { const t = Date.now(); return (this.state.getWebSockets?.() || []).filter(w => { const a = w.deserializeAttachment(); return a && t - Math.max(a.t, +(this.state.getWebSocketAutoResponseTimestamp?.(w) || 0)) < 150000; }); }
  async live(req, u) {
    if ((req.headers.get('upgrade') || '').toLowerCase() !== 'websocket') return out({error: 'upgrade'}, 426);
    if (req.headers.get('origin') && new URL(req.headers.get('origin')).host !== u.host) return out({error: 'origin'}, 403);
    if ((this.state.getWebSockets?.() || []).length >= 1500 || this.slow('ws' + await hash(req.headers.get('cf-connecting-ip') || ''), 90, 6e5)) return out({error: 'slow'}, 429);
    const [c, w] = Object.values(new WebSocketPair());
    this.state.acceptWebSocket(w); this.state.setWebSocketAutoResponse?.(new WebSocketRequestResponsePair('ping', 'pong'));
    w.serializeAttachment({q: newId(), t: Date.now(), id: '', p: null}); this.count(); return new Response(null, {status: 101, webSocket: c});
  }
  tell(o, ok, not) { const s = JSON.stringify(o); for (const w of this.socks()) if (w !== not && (!ok || ok(w.deserializeAttachment()))) try { w.send(s); } catch (e) {} }
  seen(h) { this.tell({u: h.id, f: h.f}, b => b.p || b.s); }  // 모습이나 집이 바뀌면 숲을 보는 사람에게 바로 알린다
  sat() { this.tell({c: 1}, b => b.p || b.s); }  // 누가 앉거나 일어나면 숲을 보는 사람에게 바로 알린다
  count(not) { const n = new Set(); for (const w of this.socks()) if (w !== not) { const a = w.deserializeAttachment(); n.add(a.id || a.q); } this.tell({n: n.size}, null, not); }
  async webSocketMessage(ws, m) {
    let a = ws.deserializeAttachment(); const xy = p => Array.isArray(p) && p.length === 2 && p.every(v => Number.isInteger(v) && Math.abs(v) < 1e6) ? p : null, near = (p, q) => p && q && Math.abs(p[0] - q[0]) < 1300 && Math.abs(p[1] - q[1]) < 1700;
    if (!a || typeof m !== 'string' || m.length > 200 || this.slow('m' + a.q, 60, 1e4)) return;
    let d; try { d = JSON.parse(m); } catch (e) { return; } if (!d || typeof d !== 'object') return;
    const key = typeof d.k === 'string' && /^[0-9a-f]{48}$/.test(d.k) ? await hash(d.k) : ''; if (key) a = ws.deserializeAttachment();  // 기다리는 사이 바뀌었을 수 있어 다시 읽는다
    a.t = Date.now(); const was = a.p, wid = a.id;
    if (typeof d.k === 'string') { a.id = this.H.get(this.key.get(key))?.id || ''; a.p = null; if (was && wid) this.tell({b: wid}, null, ws); }
    const h = a.id && this.H.get(a.id);
    if ('p' in d) a.p = h && !h.hid ? xy(d.p) : null;
    ws.serializeAttachment(a);
    if (typeof d.k === 'string') { this.count(); ws.send(JSON.stringify({me: a.id})); }
    if ('p' in d && a.id) { if (a.p) this.tell({p: [a.id, ...a.p]}, b => near(b.p || b.s, a.p), ws); if (was && (!a.p || !near(was, a.p))) this.tell({b: a.id}, null, ws); }
    const s = xy(d.s); if (s) { a.s = s; ws.serializeAttachment(a); const l = []; for (const w of this.socks()) { const b = w.deserializeAttachment(); if (w !== ws && b.id && b.id !== a.id && near(s, b.p) && l.length < 60) l.push([b.id, ...b.p]); } ws.send(JSON.stringify({l})); }
  }
  webSocketClose(ws) { this.bye(ws); }
  webSocketError(ws) { this.bye(ws); }
  bye(ws) { const a = ws.deserializeAttachment(); try { ws.close(1000); } catch (e) {} if (a?.id && a.p) this.tell({b: a.id}, null, ws); this.count(ws); }
  async fetch(req) {
    const u = new URL(req.url), p = u.pathname.replace(/^\/api\/forest\/?/, ''), t = Date.now(), G = req.method === 'GET';
    if (G && p === 'photo') {
      const h = this.H.get(u.searchParams.get('id')), i = u.searchParams.get('i'), w = h?.w.find(w => w.i === i && w.ph);
      const b = w && !h.hid && await this.st.get(`p:${h.id}:${i}`);
      return b ? new Response(b, {headers: {'content-type': 'image/jpeg', 'cache-control': 'private, max-age=600', 'x-content-type-options': 'nosniff', 'content-security-policy': "default-src 'none'"}}) : out({error: 'none'}, 404);
    }
    if (G && p === 'live') return this.live(req, u);
    const {a, h: me} = await this.who(req);
    if (p === 'box' || p === 'blob') { if (!G && req.method !== 'POST') return out({error: 'method'}, 405); return this.box(req, p, u, a, G); }
    if (G && p === 'map') {
      const m = new Map(); let on = 0; for (const h of this.H.values()) { const q = m.get(h.f) || [0, 0]; q[0]++; if (h.on > t) { q[1]++; on++; } m.set(h.f, q); }
      return out({all: this.H.size, on, f: [...m].sort((x, y) => x[0] - y[0]).slice(0, 400).map(([f, q]) => [f, ...q])});
    }
    if (G && p === 'wood') {
      const f = num(u.searchParams.get('f'), 99999) || me?.f || 1, l = [];
      for (const h of this.H.values()) if (h.f === f && this.open(h, me?.id)) l.push(this.card(h, t));
      return out({f, l: l.sort((x, y) => x.s - y.s), last: Math.max(1, ...[...this.H.values()].map(h => h.f)), gift: me ? me.g.length : 0});
    }
    if (G && p === 'me') return me ? out({...this.card(me, t), f: me.f}) : out({error: 'none'}, 404);
    if (G && p === 'camps') { const n = Array(CAMPS).fill(0), l = n.map(() => []); for (const [i, q] of this.C) if (t - q.t > SEAT_MS) this.C.delete(i); else { n[q.r]++; const h = this.H.get(i); if (h && !h.hid && l[q.r].length < 6) l[q.r].push({i, n: h.n, tm: q.on ? Math.round((t - q.s) / 1000) : 0, k: h.k, c: h.c, cl: h.cl, ac: h.ac, y: q.y, on: q.on, hk: q.h}); } return out({n, l}); }
    if (G && p === 'find') {
      const q = text(u.searchParams.get('q'), 8).toLowerCase(); if (!q) return out({l: []});
      const l = []; for (const h of this.H.values()) if (!h.hid && h.n.toLowerCase().includes(q)) { l.push({id: h.id, n: h.n, f: h.f, s: h.s, k: h.k, c: h.c, on: h.on > t ? 1 : 0}); if (l.length === 20) break; }
      return out({l});
    }
    if (G && p === 'house') {
      const h = this.H.get(u.searchParams.get('id')); if (!this.open(h, me?.id)) return out({error: 'none'}, 404);
      const mine = h.id === me?.id, cnt = Array(GIFTS).fill(0); for (const g of h.g) cnt[g.k]++;
      return out({...this.card(h, t), f: h.f, w: h.w, cnt, sent: !!me && h.g.some(g => g.id === me.id && t - g.t < DAY / 2), ...(mine ? {mine: 1, hid: h.hid ? 1 : 0, from: h.g.slice(-12).reverse().map(g => ({k: g.k, t: g.t, id: g.id, n: this.H.get(g.id)?.n || '이사 간 뜨친'}))} : {})});
    }
    if (G) return out({error: 'path'}, 404);
    if (req.method !== 'POST') return out({error: 'method'}, 405);
    if (!a) return out({error: 'key'}, 401);
    if (this.slow(a, 40, 6e4)) return out({error: 'slow'}, 429);
    if (p === 'photo') {
      const i = u.searchParams.get('i'), w = me?.w.find(w => w.i === i); if (!w) return out({error: 'none'}, 404);
      const b = new Uint8Array(await req.arrayBuffer()); if (b.length > 160000) return out({error: 'big'}, 413);
      if (!b.length) { w.ph = 0; await this.st.delete(`p:${me.id}:${i}`); }
      else { if (b.length < 200 || b[0] !== 0xff || b[1] !== 0xd8 || b[2] !== 0xff) return out({error: 'jpeg'}, 400); await this.st.put(`p:${me.id}:${i}`, b); w.ph = t; }
      await this.save(me); return out({ok: 1, ph: w.ph});
    }
    const raw = await req.text(); if (raw.length > 24000) return out({error: 'big'}, 413);
    let d; try { d = JSON.parse(raw || '{}'); } catch (e) { return out({error: 'json'}, 400); } if (!d || typeof d !== 'object') return out({error: 'json'}, 400);
    if (p === 'acct') return this.acct(req, d, a, me);
    if (p === 'join') {
      if (me) return out({id: me.id, f: me.f, s: me.s});
      if (this.H.size >= 6000) return out({error: 'full'}, 503);
      // 같은 인터넷 주소에서 한 시간에 30집까지 (주소는 저장하지 않는다)
      if (this.slow('ip' + await hash(req.headers.get('cf-connecting-ip') || ''), 30, 36e5)) return out({error: 'slow'}, 429);
      if (!okKind(d.k)) return out({error: 'kind'}, 400);
      const h = {id: newId(), a, ...this.place(ID.test(d.near) ? d.near : ''), n: nice(d.n, 8, '뜨친'), k: d.k, c: HEX.test(d.c) ? d.c : '#E8B25C', cl: HEX.test(d.cl) ? d.cl : '#D98891', ac: ACC(d.ac), dc: DC(d.dc), o: HEX.test(d.o) ? d.o : '#F09A9F', w: this.works(d.w), on: 0, t, b: t, g: [], rp: [], hid: 0};
      this.H.set(h.id, h); this.key.set(a, h.id); await this.save(h); this.seen(h); return out({id: h.id, f: h.f, s: h.s});
    }
    if (!me) return out({error: 'join'}, 403);
    // 공터: 저장하지 않고 기억만 한다. 70초 소식이 없으면 일어난 것으로 본다. 한 자리에 일곱 명, 넘치면 옆자리가 새로 생긴다
    if (p === 'camp') {
      const r = Math.floor(+d.r); if (!(r >= 0 && r < CAMPS)) { if (this.C.delete(me.id)) this.sat(); return out({ok: 1}); }
      for (const [i, q] of this.C) if (t - q.t > SEAT_MS) this.C.delete(i);
      let q = this.C.get(me.id);
      if (!q || q.r !== r) { const n = new Map(); for (const v of this.C.values()) if (v.r === r) n.set(v.g, (n.get(v.g) || 0) + 1); let g = [...n].filter(v => v[1] < 7).sort((a, b) => b[1] - a[1] || a[0] - b[0])[0]?.[0]; if (g === undefined) { g = 1; while (n.has(g)) g++; } q = {r, g, b: t, e: null, et: 0}; this.C.set(me.id, q); this.sat(); }
      q.t = t; q.on = d.on ? 1 : 0; q.s = t - Math.max(0, Math.min(864e5, (+d.tm || 0) * 1000)); q.h = d.h ? 1 : 0; q.y = HEX.test(d.y) ? d.y : '#AE3A5B'; if (Number.isInteger(d.e) && d.e >= 0 && d.e < 5) { q.e = d.e; q.et = t; }
      const l = []; for (const [i, v] of this.C) { const h = this.H.get(i); if (i !== me.id && h && !h.hid && v.r === r && v.g === q.g) l.push({id: i, n: h.n, k: h.k, c: h.c, cl: h.cl, ac: h.ac, y: v.y, on: v.on, tm: v.on ? Math.round((t - v.s) / 1000) : 0, hk: v.h, e: t - v.et < 40000 ? v.e : null, b: v.b}); }
      return out({g: q.g, l: l.sort((a, b) => a.b - b.b)});
    }
    if (p === 'move') {  // 빈 터로 집 옮기기
      const f = Math.floor(+d.f), s = Math.floor(+d.s), last = Math.max(6, ...[...this.H.values()].map(h => h.f));
      if (!(f >= 1 && f <= last && s >= 0 && s < LOTS)) return out({error: 'bad'}, 400);
      if (!this.lots(f).includes(s)) return out({error: 'taken'}, 409);
      this.seen(me); me.f = f; me.s = s; await this.save(me); this.seen(me); return out({ok: 1, f, s});
    }
    if (p === 'put') {
      const look = () => [me.k, me.n, me.c, me.cl, me.o, me.ac, me.dc, !!d.on, me.w.slice(0, 3).map(w => w.k + w.c)].join(), was = look() + (me.on > t);
      if (d.k !== undefined) { if (!okKind(d.k)) return out({error: 'kind'}, 400); me.k = d.k; }
      if (d.n !== undefined) me.n = nice(d.n, 8, me.n); for (const q of ['c', 'cl', 'o']) if (HEX.test(d[q])) me[q] = d[q]; if (d.ac !== undefined) me.ac = ACC(d.ac); if (d.dc !== undefined) me.dc = DC(d.dc);
      if (d.w !== undefined) { const w = this.works(d.w, me.w); for (const x of me.w) if (x.ph && !w.some(y => y.i === x.i)) await this.st.delete(`p:${me.id}:${x.i}`); me.w = w; }
      me.on = d.on ? t + 6 * 6e4 : 0; me.t = t; await this.save(me); if (look() + (me.on > t) !== was) this.seen(me); return out({ok: 1, f: me.f, s: me.s});
    }
    if (p === 'leave') {
      for (const w of me.w) if (w.ph) await this.st.delete(`p:${me.id}:${w.i}`);
      this.H.delete(me.id); this.C.delete(me.id); this.key.delete(a); await this.st.delete('h:' + me.id); { const u = await this.st.get('k:' + a); if (u) { await this.st.delete('k:' + a); await this.st.delete('u:' + u); for (const x of await this.st.get('bi:' + u) || []) await this.st.delete('bf:' + u + ':' + x); await this.st.delete('bi:' + u); await this.st.delete('b:' + u); } } this.seen(me);
      // 남의 집에 남긴 선물 기록에서도 이 사람을 지운다
      for (const h of this.H.values()) if (h.g.some(g => g.id === me.id) || h.rp.includes(me.id)) { h.g = h.g.filter(g => g.id !== me.id); h.rp = h.rp.filter(i => i !== me.id); await this.save(h); }
      return out({ok: 1});
    }
    const to = this.H.get(d.to);
    if (p === 'gift') {
      if (!this.open(to, '') || to.id === me.id) return out({error: 'none'}, 404); const k = +d.g; if (!(Number.isInteger(k) && k >= 0 && k < GIFTS)) return out({error: 'gift'}, 400);
      if (to.g.some(g => g.id === me.id && t - g.t < DAY / 2)) return out({error: 'sent'}, 409);
      to.g.push({id: me.id, k, t}); to.g = to.g.slice(-200); await this.save(to); return out({ok: 1});
    }
    // 서로 다른 세 집이 신고하면 가려진다. 갓 이사 온 집의 신고는 하루 뒤부터 센다
    if (p === 'report') {
      if (!to || to.id === me.id) return out({error: 'none'}, 404); if (!to.rp.includes(me.id)) to.rp.push(me.id);
      if (to.rp.filter(i => t - (this.H.get(i)?.b || t) > DAY).length >= 3) to.hid = 1; await this.save(to); return out({ok: 1});
    }
    return out({error: 'path'}, 404);
  }
}
export const forest = (req, env) => env.FOREST ? env.FOREST.get(env.FOREST.idFromName('main')).fetch(req) : out({error: 'setup'}, 503);
