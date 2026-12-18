// 불기둥 챔피언 마지막 검증 도구 (개발용 · 평소 앱은 이 파일을 읽지 않는다. 주소에 ?verify=1 이 있을 때만 맨 먼저 읽힘)
// 2026-12-03 해기: "내릴 때마다 '미너비니 추천 A 25' 이런 게 바뀌는 곳이 생겨. 마지막 검증 단계가 있어야 할 것 같아. 느리거나 그런 것도 체크하고."
//
// 보통은 직접 부르지 않고 검증 화면(verify.html)이 화면마다 불러서 쓴다. 따로 볼 때는:
//   앱을 ?demo=화면&verify=1 로 열면(폰 너비 360) 처음부터 오류·긴 작업·화면 밀림을 모은다. &slow=300 을 붙이면 통신을 요청마다 0.3초 늦춘다.
//   await TTV.check({refresh:true})   이 화면을 기준대로 다 검사 → {ok, fails, warns, nums}
//   TTV.screen() · await TTV.late(2500) · await TTV.refresh() · TTV.perf() · await TTV.cold('tMine')   하나씩 따로
//   await TTV.press(8)   펼쳐지는 줄과 물길 지도 칸을 하나씩 눌러, 펼친 상태에서 깨진 글(null 등)·넘침·끝나지 않는 '불러오는 중'을 봄
// 전체 순서와 기준은 trend-design 스킬의 '마지막 검증' 칸에 있다.
window.TTV = (() => {
  // ── 통과 기준 ──
  const LIM = {
    settle: 2500,      // 화면이 다 채워지기까지(ms). 보통 통신
    settleSlow: 4500,  // 요청마다 0.3초 늦췄을 때. 하나 받고 다음 걸 받는 식으로 줄줄이 이어지면 여기서 걸림
    refresh: 5000,     // 당겨서 새로 받기가 끝나기까지
    shift: 0.1,        // 뜨는 동안 화면이 밀린 점수(먼저 뜬 칸이 나중 칸에 밀려 움직인 정도). 0.1 넘으면 눈에 띔
    long: 250,         // 화면이 멈춘 듯한 긴 작업(ms). 폰은 컴퓨터보다 3~4배 느려서 컴퓨터의 250ms는 폰의 1초쯤
    req: 2000,         // 요청 하나가 이보다 오래 걸리면 걸림(ms). 800ms 넘으면 살펴볼 것
    reqWarn: 800,
    tap: 40,           // 누르는 자리 최소 크기(px)
    font: 14           // 글씨 최소 크기(px). 디자인 규칙: 13 이하 금지(아래 탭 이름만 예외 · 탭은 검사 범위 밖)
  };
  // 긴 작업은 '긴 화면 그리기'(long-animation-frame, 크롬 123+)로 잰다: 이 화면에서 난 것만 잡히고 어느 함수인지도 나옴.
  // 옛 방식(longtask)은 옆 화면(검증 화면의 다른 틀)의 작업까지 잡혀서, 새 방식을 못 쓸 때만 씀
  const S = { err: [], long: [], cls: [], loaf: [], junkSeen: [], on: false, loafOK: false };
  const JUNK = /\b(undefined|null|NaN|Infinity)\b|\[object |\$\{|%null|null%/;
  try { S.loafOK = PerformanceObserver.supportedEntryTypes.includes('long-animation-frame'); } catch (e) {}
  const longs = () => S.loafOK ? S.loaf.map(x => x.d) : S.long;
  // 보이는지: 크기가 있고 숨김이 아님. 접힌 칸(details) 안은 크기가 잡혀 있어도 안 보이는 것이라 checkVisibility로 걸러냄(전에는 접힌 칸 안 글이 넘침·줄바꿈으로 잘못 잡혔음)
  const vis = e => { if (!e || !e.getBoundingClientRect) return false; if (e.checkVisibility && !e.checkVisibility()) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const view = () => [...document.querySelectorAll('#view')].find(vis) || document.body;
  const tag = e => { if (!e || !e.tagName) return ''; const c = (typeof e.className === 'string' ? e.className : '').trim().split(/\s+/).filter(Boolean).slice(0, 2).join('.'); return e.tagName.toLowerCase() + (c ? '.' + c : ''); };
  const path = e => { const a = []; for (let x = e; x && x.id !== 'view' && x !== document.body && a.length < 3; x = x.parentElement) a.unshift(tag(x)); return a.join(' > '); };
  const txt = (s, n) => String(s == null ? '' : s).replace(/\s+/g, ' ').trim().slice(0, n || 40);
  const sec = ms => (ms / 1000).toFixed(1);

  function install() {
    if (S.on) return; S.on = true;
    addEventListener('error', e => S.err.push(txt(e.message, 120)));
    addEventListener('unhandledrejection', e => S.err.push('약속 실패: ' + txt(e.reason && (e.reason.message || e.reason), 120)));
    const ce = console.error; console.error = (...a) => { S.err.push('console.error: ' + txt(a.map(x => (x && x.message) || x).join(' '), 120)); ce.apply(console, a); };
    // 깨진 글 지켜보기: 화면에 null·undefined·NaN 같은 글이 잠깐이라도 찍히면 남김(다 뜬 뒤에는 사라져도 폰에선 보임)
    try { const noteJ = n => { const p = n.parentElement; if (!p || /^(SCRIPT|STYLE)$/.test(p.tagName)) return; const s = n.nodeValue || ''; if (JUNK.test(s)) { const k = txt(s, 60); if (!S.junkSeen.some(x => x.text === k)) S.junkSeen.push({ text: k, at: path(p) }); } };
      new MutationObserver(L => { for (const m of L) { if (m.type === 'characterData') noteJ(m.target); for (const a of m.addedNodes) { if (a.nodeType === 3) noteJ(a); else if (a.nodeType === 1) { const tw = document.createTreeWalker(a, NodeFilter.SHOW_TEXT); for (let t; (t = tw.nextNode());) noteJ(t); } } } }).observe(document.documentElement, { subtree: true, childList: true, characterData: true }); } catch (e) {}
    try { new PerformanceObserver(l => { for (const e of l.getEntries()) S.long.push(Math.round(e.duration)); }).observe({ type: 'longtask', buffered: true }); } catch (e) {}
    // 긴 작업이 어느 코드에서 났는지(크롬 123+): 가장 오래 걸린 함수 이름을 남김
    try { new PerformanceObserver(l => { for (const e of l.getEntries()) { const sc = (e.scripts || []).slice().sort((a, b) => b.duration - a.duration)[0]; S.loaf.push({ d: Math.round(e.duration), t: Math.round(e.startTime), fn: sc ? (sc.sourceFunctionName || String(sc.invoker || '').slice(-30)) : '', layout: sc ? Math.round(sc.forcedStyleAndLayoutDuration || 0) : 0 }); } }).observe({ type: 'long-animation-frame', buffered: true }); } catch (e) {}
    try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) S.cls.push({ v: +e.value.toFixed(4), t: Math.round(e.startTime), src: (e.sources || []).slice(0, 2).map(s => path(s.node && s.node.nodeType === 1 ? s.node : s.node && s.node.parentElement)) }); }).observe({ type: 'layout-shift', buffered: true }); } catch (e) {}
  }
  const shiftSum = from => +S.cls.slice(from || 0).reduce((a, c) => a + c.v, 0).toFixed(3);

  // 화면이 다 채워질 때까지: '불러오는 중'(.loading)·기다리는 칸([data-wait])이 없고, 화면이 quiet(ms) 동안 안 바뀜.
  // ms = 부른 때부터 마지막으로 바뀐 때까지, at = 페이지를 열기 시작한 때부터 마지막으로 바뀐 때까지
  function settle(quiet, max) {
    quiet = quiet || 600; max = max || 20000;
    return new Promise(res => { const t0 = performance.now(); let last = performance.now();
      const mo = new MutationObserver(() => { last = performance.now(); }); mo.observe(document.body, { subtree: true, childList: true, characterData: true });
      const iv = setInterval(() => { const now = performance.now(), busy = !!view().querySelector('.loading,[data-wait]');
        if ((!busy && now - last >= quiet) || now - t0 > max) { clearInterval(iv); mo.disconnect(); res({ ms: Math.round(last - t0), at: Math.round(last), timeout: now - t0 > max, loading: busy }); } }, 60); });
  }

  // ① 줄바꿈: 낱말·숫자가 중간에 갈림 / 줄 끝에 '·'만 매달림 / 마지막 줄에 한두 글자
  function wraps(root) {
    const out = [], w = document.createTreeWalker(root || view(), NodeFilter.SHOW_TEXT);
    for (let t; (t = w.nextNode());) {
      const s = t.nodeValue; if (!s || s.trim().length < 2) continue; const pe = t.parentElement; if (!vis(pe) || pe.closest('svg')) continue;
      const rg = document.createRange(), tops = [];
      for (let i = 0; i < s.length; i++) { rg.setStart(t, i); rg.setEnd(t, i + 1); const rc = rg.getClientRects()[0]; tops.push(rc ? Math.round(rc.top) : null); }
      const is = [];
      for (let i = 1; i < s.length; i++) {
        if (tops[i] == null || tops[i - 1] == null || Math.abs(tops[i] - tops[i - 1]) < 6) continue;
        const a = s[i - 1], b = s[i];
        const enHyph = a === '-' && /[A-Za-z]/.test(s[i - 2] || '') && /[A-Za-z]/.test(b);   // 영어 낱말을 줄표에서 나눈 것(first-|quarter)은 정상이라 잡지 않음
        if (!enHyph && /[0-9A-Za-z가-힣.,%+\-$]/.test(a) && /[0-9A-Za-z가-힣.,%]/.test(b)) is.push('낱말 중간: …' + s.slice(Math.max(0, i - 8), i) + '|' + s.slice(i, i + 6));
        let j = i - 1; while (j >= 0 && /[\s ⁠]/.test(s[j])) j--; if (j >= 0 && s[j] === '·') is.push("줄 끝 '·': …" + s.slice(Math.max(0, j - 10), j + 1) + ' ↵ ' + s.slice(i, i + 8));
      }
      const tp = tops.filter(x => x != null); if (tp.length && tp[tp.length - 1] - tp[0] > 6) { const n = tp.filter(x => x === tp[tp.length - 1]).length, tail = s.slice(s.length - n).trim(); if (tail.length > 0 && tail.length <= 2 && !t.nextSibling) is.push('마지막 줄 ' + tail.length + '글자: …' + s.slice(-12)); }
      if (is.length) out.push({ at: path(pe), text: txt(s), is });
    }
    return out;
  }

  // ② 넘침·잘림: 화면이 옆으로 밀림 / 글이 '…'로 잘림 / 칸 밖으로 삐져나감. (.sr = 화면 낭독용으로 일부러 숨긴 글은 뺌)
  function overflow(root) {
    const out = [], W = innerWidth, V = root || view();
    if (document.documentElement.scrollWidth > W + 1) out.push({ at: 'html', why: '화면이 옆으로 ' + (document.documentElement.scrollWidth - W) + 'px 넘침' });
    for (const e of V.querySelectorAll('*')) { if (!vis(e) || e.closest('.sr,svg')) continue; const cs = getComputedStyle(e), r = e.getBoundingClientRect();
      if (r.right > W + 1 && r.left < W && cs.position !== 'fixed' && !e.closest('.fbar,[data-scrollx]')) out.push({ at: path(e), why: '오른쪽으로 ' + Math.round(r.right - W) + 'px 삐져나감', text: txt(e.textContent, 24) });
      if (e.children.length === 0 && e.scrollWidth > e.clientWidth + 1 && /hidden|clip/.test(cs.overflowX) && e.textContent.trim()) out.push({ at: path(e), why: cs.textOverflow === 'ellipsis' ? "글이 '…'로 잘림" : '글이 잘림', text: txt(e.textContent, 30) }); }
    return out.slice(0, 30);
  }

  // ③ 작은 글씨(14px 미만) · 누르는 자리(40px 미만). 그림(svg) 안 글씨와 ✓·✕ 같은 기호 하나짜리 표시는 글씨로 치지 않음
  function small() {
    const fs = [], tap = [], seen = new Set(), V = view();
    const w = document.createTreeWalker(V, NodeFilter.SHOW_TEXT);
    for (let t; (t = w.nextNode());) { const s = t.nodeValue.trim(); if (!s) continue; const pe = t.parentElement; if (!vis(pe) || seen.has(pe) || pe.closest('svg,.sr')) continue; seen.add(pe);
      if (/^[^0-9A-Za-z가-힣]{1,2}$/.test(pe.textContent.trim())) continue;
      const px = parseFloat(getComputedStyle(pe).fontSize); if (px < LIM.font) fs.push({ at: path(pe), px, text: txt(pe.textContent, 24) }); }
    for (const e of V.querySelectorAll('button,a[href],[role=button],summary,input,select')) { if (!vis(e) || e.closest('.sr')) continue; const r = e.getBoundingClientRect(), af = getComputedStyle(e, '::after');
      let w2 = r.width, h2 = r.height; if (af && af.content !== 'none' && af.position === 'absolute') { w2 = Math.max(w2, parseFloat(af.width) || 0); h2 = Math.max(h2, parseFloat(af.height) || 0); }   // 보이는 크기는 두고 누르는 자리만 넓힌 것(::after)
      if (Math.min(w2, h2) < LIM.tap) tap.push({ at: path(e), size: Math.round(w2) + '×' + Math.round(h2), text: txt(e.textContent || e.getAttribute('aria-label'), 20) }); }
    return { fs: fs.slice(0, 20), tap: tap.slice(0, 20) };
  }

  // ④ 깨진 글: undefined·null·NaN 같은 글이 화면에 보임
  function junk(root) {
    const out = [], w = document.createTreeWalker(root || view(), NodeFilter.SHOW_TEXT);
    for (let t; (t = w.nextNode());) { const s = t.nodeValue; if (!vis(t.parentElement)) continue; if (JUNK.test(s)) out.push({ at: path(t.parentElement), text: txt(s, 50) }); }
    return out;
  }

  // ⑤ 저절로 바뀌는 곳: ms 동안 보이는 화면에서 글이 바뀌거나 칸이 생기고 없어지거나 자리가 밀린 곳
  function late(ms, V) {
    ms = ms || 2500; V = V || view();
    return new Promise(res => { const ch = [], pos = new Map(), key = [...V.querySelectorAll('.grp,.card,.rows,.fbar,.hcard,.srch,.rowwrap')].filter(vis).slice(0, 80);
      for (const e of key) pos.set(e, Math.round(e.getBoundingClientRect().top + scrollY));
      const mo = new MutationObserver(L => { for (const m of L) { const host = m.target.nodeType === 1 ? m.target : m.target.parentElement; if (!host || (!V.contains(host) && host !== V)) continue;
        if (m.type === 'characterData') ch.push({ kind: '글 바뀜', at: path(host), from: txt(m.oldValue, 30), to: txt(m.target.nodeValue, 30) });
        else if (m.type === 'childList') { const add = [...m.addedNodes].filter(n => n.nodeType === 1 || (n.nodeType === 3 && n.nodeValue.trim())), rem = [...m.removedNodes].filter(n => n.nodeType === 1 || (n.nodeType === 3 && n.nodeValue.trim()));
          if (add.length || rem.length) ch.push({ kind: rem.length && add.length ? '바꿔 넣음' : add.length ? '새로 생김' : '없어짐', at: path(host), from: txt(rem.map(n => n.textContent).join(' '), 30), to: txt(add.map(n => n.textContent).join(' '), 30) }); } } });
      mo.observe(V, { subtree: true, childList: true, characterData: true, characterDataOldValue: true });
      setTimeout(() => { mo.disconnect(); const moved = []; for (const [e, y] of pos) { if (!e.isConnected) continue; const y2 = Math.round(e.getBoundingClientRect().top + scrollY); if (Math.abs(y2 - y) > 2) moved.push({ at: path(e), dy: y2 - y, text: txt(e.textContent, 20) }); }
        res({ n: ch.length, changes: ch.slice(0, 25), moved: moved.slice(0, 12) }); }, ms); });
  }

  // 앱이 기억해 둔 자료를 비움(당겨서 새로 받기가 하는 것과 같게)
  function forget() { try { for (const k in QC) delete QC[k]; MKT = null; AGP = null; WDEP = null; FUND2 = null; HIST = null; FLP = FPP = FLL = FSP = null; watch.pt = 0; } catch (e) {} }

  // ⑥ 당겨서 새로 받기: 걸린 시간, 그리고 바꿔 끼운 뒤에 바뀌는 곳(있으면 안 됨)
  async function refresh(after) {
    if (typeof softRefresh !== 'function') return { err: 'softRefresh 없음' };
    scrollTo(0, 0); const before = txt(view().textContent, 100000), t0 = performance.now(), n0 = S.cls.length;
    forget(); await softRefresh(); const ms = Math.round(performance.now() - t0), same = txt(view().textContent, 100000) === before;
    const l = await late(after || 3000);
    return { ms, sameText: same, lateAfterSwap: l.n, changes: l.changes, moved: l.moved, views: document.querySelectorAll('#view').length, shift: shiftSum(n0) };
  }

  // ⑦ 속도·오류: 느린 요청, 긴 작업, 오류, 화면 밀림 점수
  function perf() {
    const R = performance.getEntriesByType('resource').map(e => ({ u: e.name.replace(location.origin, '').replace(/[?&](v|d)=[^&]*/g, '').slice(-60), ms: Math.round(e.duration), kb: Math.round((e.transferSize || 0) / 1024), st: e.responseStatus || 0 }));
    const nav = performance.getEntriesByType('navigation')[0] || {};
    return { requests: R.length, slow: R.filter(r => r.ms >= LIM.reqWarn).sort((a, b) => b.ms - a.ms).slice(0, 8), failed: R.filter(r => r.st >= 400), totalKb: R.reduce((a, r) => a + r.kb, 0),
      html: { ms: Math.round(nav.responseEnd || 0), kb: Math.round((nav.transferSize || 0) / 1024), dom: Math.round(nav.domContentLoadedEventEnd || 0) },
      longTasks: { n: longs().length, max: Math.max(0, ...longs()), over: longs().filter(x => x >= LIM.long).length, where: S.loaf.slice().sort((a, b) => b.d - a.d).slice(0, 2).filter(x => x.d >= 80).map(x => x.d + 'ms ' + (x.fn || '?') + (x.layout > 20 ? ' (화면 다시 재기 ' + x.layout + 'ms)' : '')).join(' / ') }, shift: shiftSum(), shifts: S.cls.filter(c => c.v >= 0.01).slice(0, 8), errors: S.err.slice(0, 10) };
  }

  // ⑧ 느린 통신 흉내: 받아 오는 요청마다 ms씩 늦춤(폰 통신처럼). 요청이 줄줄이 이어진 화면일수록 크게 느려져서, 어디가 느린지 드러남. slow(0)이면 되돌림
  let F0 = null;
  function slow(ms) { if (!F0) F0 = window.fetch.bind(window); window.fetch = ms > 0 ? (...a) => new Promise(r => setTimeout(r, ms)).then(() => F0(...a)) : F0; return ms; }
  // 탭을 눌러 다 채워질 때까지 걸린 시간 (id: tToday·tFlow·tHome·tWatch·tMine)
  async function tab(id) { const b = document.getElementById(id); if (!b) return { err: 'no tab ' + id }; const t0 = performance.now(); b.click(); const r = await settle(600, 25000); return { ms: Math.max(0, Math.round(r.ms)), timeout: r.timeout, total: Math.round(performance.now() - t0) }; }
  // 기억해 둔 자료를 비우고 탭을 처음 여는 것처럼 열기: 걸린 시간과 그동안 화면이 밀린 점수
  async function cold(id) { forget(); const n0 = S.cls.length, r = await tab(id); return { ms: r.ms, timeout: r.timeout, shift: shiftSum(n0), shifts: S.cls.slice(n0).filter(c => c.v >= 0.01).slice(0, 6) }; }

  // ⑨ 눌러 보기: 펼쳐지는 줄(.rowi[aria-expanded])과 물길 지도 칸을 하나씩 눌러, 펼친 상태에서 깨진 글·넘침·줄바꿈·끝나지 않는 '불러오는 중'을 봄.
  // max = 화면마다 눌러 볼 줄 수(물길 칸은 그 두 배까지). 추천 목록처럼 긴 목록을 끝까지 보려면 큰 수를 넘김(verify.html?deep=1)
  async function press(max) {
    max = max || 8; const res = { rows: 0, tiles: 0, junk: [], overflow: [], wraps: [], stuck: [] }, sleep = ms => new Promise(r => setTimeout(r, ms)), add = (a, s) => { if (!a.includes(s)) a.push(s); };
    // '나머지 n개 보기'는 눌러서 목록을 다 편다
    for (let k = 0; k < 6; k++) { const m = [...view().querySelectorAll('.rowwrap > .rowi')].find(b => vis(b) && b.querySelector('.more') && /^나머지/.test(b.textContent.trim())); if (!m) break; m.click(); await sleep(120); }
    const list = () => [...view().querySelectorAll('.rowwrap > .rowi[aria-expanded]')].filter(vis), n = Math.min(max, list().length);
    for (let i = 0; i < n; i++) { let b = list()[i]; if (!b) break; const name = txt(b.textContent, 14), was = b.getAttribute('aria-expanded') === 'true'; if (!was) b.click();
      const t0 = performance.now(); let w = null;
      while (performance.now() - t0 < 6000) { await sleep(100); b = list()[i]; w = b && b.parentElement; if (!w) break; const d = w.querySelector('.rowd'); if (d && !w.querySelector('.loading,[data-wait]')) break; if (!d && performance.now() - t0 > 900) break; }
      if (!w) continue;
      w.querySelectorAll('details:not([open])').forEach(d => { d.open = true; }); await sleep(160);
      if (w.querySelector('.loading,[data-wait]')) add(res.stuck, name);
      junk(w).forEach(x => add(res.junk, name + ': ' + x.text)); overflow(w).forEach(x => add(res.overflow, name + ': ' + x.why + ' [' + x.at + ']'));
      wraps(w).forEach(x => x.is.filter(s => !s.startsWith('마지막')).forEach(s => add(res.wraps, name + ': ' + s)));
      res.rows++; b = list()[i]; if (!was && b && b.getAttribute('aria-expanded') === 'true') { b.click(); await sleep(80); } }
    // 숫자 칸 가운데 누르면 아래에 펼쳐지는 것(겨루기의 미너비니·나·Claude)
    const cells = () => [...view().querySelectorAll('.kv > button[aria-expanded]')].filter(vis);
    for (let i = 0; i < cells().length; i++) { let b = cells()[i]; if (!b) break; const name = '겨루기 ' + txt(b.querySelector('span') ? b.querySelector('span').textContent : b.textContent, 8), g = b.closest('.grp') || view(); if (b.getAttribute('aria-expanded') !== 'true') b.click(); await sleep(350);
      g.querySelectorAll('details:not([open])').forEach(d => { d.open = true; }); [...g.querySelectorAll('.ehr[aria-expanded="false"]')].slice(0, 3).forEach(r => r.click()); await sleep(250);   // 접는 줄과 들고 있는 것 표의 줄도 펼쳐서 봄
      if (g.querySelector('.loading,[data-wait]')) add(res.stuck, name);
      junk(g).forEach(x => add(res.junk, name + ': ' + x.text)); overflow(g).forEach(x => add(res.overflow, name + ': ' + x.why + ' [' + x.at + ']'));
      wraps(g).forEach(x => x.is.filter(s => !s.startsWith('마지막')).forEach(s => add(res.wraps, name + ': ' + s)));
      const sm = small(); sm.fs.forEach(x => add(res.overflow, name + ': 글씨 ' + x.px + 'px "' + x.text + '"')); sm.tap.forEach(x => add(res.overflow, name + ': 누르는 자리 ' + x.size + ' "' + x.text + '"'));
      res.rows++; b = cells()[i]; if (b && b.getAttribute('aria-expanded') === 'true') { b.click(); await sleep(120); } }
    const tiles = () => [...view().querySelectorAll('svg g.run, svg g.new, svg g.dry, svg g.unk')], nt = Math.min(tiles().length, max * 2);
    for (let i = 0; i < nt; i++) { const g = tiles()[i]; if (!g) break; const name = txt(g.textContent, 12); g.dispatchEvent(new MouseEvent('click', { bubbles: true })); await sleep(380);
      view().querySelectorAll('details:not([open])').forEach(d => { d.open = true; }); await sleep(160);
      junk().forEach(x => add(res.junk, name + ': ' + x.text)); overflow().forEach(x => add(res.overflow, name + ': ' + x.why + ' [' + x.at + ']'));
      wraps().forEach(x => x.is.filter(s => !s.startsWith('마지막')).forEach(s => add(res.wraps, name + ': ' + s))); res.tiles++; }
    return res;
  }

  // ⑨ 마감 (2026-12-13 해기 "그냥 내가 하라고 해서 하는 게 아닌 변태 디자인 마감이 필요해 · 애플 디자이너라면 검증 기능 넣어"):
  //   눈으로는 지나치기 쉬운 어긋남을 화면마다 숫자로 잼. 시킨 곳만 고치는 게 아니라 검사가 먼저 찾아냄
  //   굵기(400·600·700만) · 카드 가장자리 · 카드 사이 간격 · 카드 안쪽 옆 여백 · 거의 맞다 만 글줄(1~3px) · 나란한 숫자의 소수 자리 · 그래프 오른쪽 끝 · 모서리 둥글기 · 글자 대비
  const CARD = '.card,.mm,.hcard,.dlist,.rows';
  const rgb = s => { const m = /rgba?\(([^)]+)\)/.exec(s || ''); if (!m) return null; const a = m[1].split(/[,\s/]+/).filter(Boolean).map(Number); return { r: a[0], g: a[1], b: a[2], a: a.length > 3 ? a[3] : 1 }; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const mode = a => { const m = new Map(); a.forEach(v => m.set(v, (m.get(v) || 0) + 1)); let b = null, n = 0; m.forEach((c, v) => { if (c > n) { n = c; b = v; } }); return b; };
  const half = v => Math.round(v * 2) / 2;
  function textLeft(e) { for (const n of e.childNodes) { if (n.nodeType === 3 && n.nodeValue.trim()) { const r = document.createRange(); r.selectNodeContents(n); const q = [...r.getClientRects()].find(x => x.width > 0); if (q) return q; } } return null; }
  // 위아래로 쌓인 칸인가(옆으로 나란히 놓인 칸은 왼쪽·오른쪽 여백이 달라도 됨)
  const stacked = e => { const p = e.parentElement; if (!p) return false; const s = getComputedStyle(p); return s.display === 'block' || (/flex/.test(s.display) && /^column/.test(s.flexDirection)) || (/grid/.test(s.display) && s.gridTemplateColumns.trim().split(/\s+/).length === 1 && !/column/.test(s.gridAutoFlow)); };
  function finish(root) {
    const out = [], V = root || view(), W = innerWidth, R = e => e.getBoundingClientRect(), seen = new Set();
    const add = (rule, why, e, t) => { const k = rule + '|' + why + '|' + (e ? path(e) : ''); if (seen.has(k) || out.length >= 80) return; seen.add(k); out.push({ rule, why, at: e ? path(e) : '', text: txt(t != null ? t : e && e.textContent, 22) }); };
    // 1) 굵기
    for (const scope of [V, document.querySelector('header'), document.querySelector('nav')]) { if (!scope) continue; const w = document.createTreeWalker(scope, NodeFilter.SHOW_TEXT);
      for (let t; (t = w.nextNode());) { if (!t.nodeValue.trim()) continue; const pe = t.parentElement; if (!vis(pe) || pe.closest('svg,.sr')) continue; const fw = +getComputedStyle(pe).fontWeight; if (![400, 600, 700].includes(fw)) add('굵기', '굵기 ' + fw, pe); } }
    // 2) 카드 가장자리 · 3) 카드 사이 간격
    const kids = [...V.children].filter(e => vis(e) && !/fixed|absolute|sticky/.test(getComputedStyle(e).position)), wide = kids.filter(e => R(e).width > W * 0.5);
    if (wide.length > 1) { const L0 = mode(wide.map(e => half(R(e).left))), R0 = mode(wide.map(e => half(R(e).right)));
      wide.forEach(e => { const r = R(e); if (Math.abs(r.left - L0) > 0.6 || Math.abs(r.right - R0) > 0.6) add('가장자리', '왼쪽 ' + half(r.left) + ' · 오른쪽 끝에서 ' + half(W - r.right) + ' (다른 칸은 ' + L0 + ' · ' + half(W - R0) + ')', e); });
      if (Math.abs(L0 - (W - R0)) > 0.6) add('가장자리', '화면 왼쪽 여백 ' + L0 + ' · 오른쪽 여백 ' + half(W - R0), wide[0], '');
      const gaps = []; for (let i = 1; i < kids.length; i++) gaps.push([half(R(kids[i]).top - R(kids[i - 1]).bottom), kids[i]]);
      if (gaps.length > 1) { const G0 = mode(gaps.map(g => g[0])); gaps.forEach(([g, e]) => { if (Math.abs(g - G0) > 1) add('간격', '위 칸과 ' + g + ' (다른 칸은 ' + G0 + ')', e); }); } }
    // 4) 카드 안쪽 옆 여백 · 5) 거의 맞다 만 글줄 · 8) 모서리
    const cards = [...V.querySelectorAll(CARD)].filter(c => vis(c) && !(c.parentElement && c.parentElement.closest(CARD))), rad = [];
    for (const c of cards) { const cr = R(c), cs = getComputedStyle(c); if (cr.width < W * 0.5) continue; rad.push([parseFloat(cs.borderTopLeftRadius) || 0, c]);
      const xs = [], inner = cr.width - 2 * (parseFloat(cs.paddingLeft) || 0); let T = 1e9, B = 1e9, T2 = 1e9, B2 = 1e9, bad = null;
      const w = document.createTreeWalker(c, NodeFilter.SHOW_TEXT);
      for (let t; (t = w.nextNode());) { if (!t.nodeValue.trim()) continue; const pe = t.parentElement; if (!vis(pe) || pe.closest('svg,.sr,details:not([open])>:not(summary)')) continue; const rg = document.createRange(); rg.selectNodeContents(t);
        const tp = pe.closest('button,a[href],[role=button],summary'), rs = tp && tp !== c && c.contains(tp) ? [R(tp)] : rg.getClientRects();
        for (const q of rs) { if (q.width <= 0 || q.top < cr.top - 1 || q.bottom > cr.bottom + 1) continue; T = Math.min(T, q.top - cr.top); B = Math.min(B, cr.bottom - q.bottom); }
        for (const q of rg.getClientRects()) { if (q.width <= 0 || q.top < cr.top - 1 || q.bottom > cr.bottom + 1) continue; T2 = Math.min(T2, q.top - cr.top); B2 = Math.min(B2, cr.bottom - q.bottom); } }
      for (const e of c.querySelectorAll('*')) { if (!vis(e) || e.closest('.sr') || (e.closest('svg') && e.tagName.toLowerCase() !== 'svg')) continue; const q = R(e), s = getComputedStyle(e), b = rgb(s.backgroundColor), box = e.tagName.toLowerCase() === 'svg' || /^(IMG|INPUT|TEXTAREA|SELECT)$/.test(e.tagName) || (b && b.a > 0.04) || s.backgroundImage !== 'none';
        if (box && q.top >= cr.top - 1 && q.bottom <= cr.bottom + 1 && !/absolute|fixed/.test(s.position)) { T = Math.min(T, q.top - cr.top); B = Math.min(B, cr.bottom - q.bottom); T2 = Math.min(T2, q.top - cr.top); B2 = Math.min(B2, cr.bottom - q.bottom); }
        if (!bad && box && q.width >= inner * 0.7 && q.width < cr.width - 1 && !/absolute|fixed/.test(s.position) && !/^inline/.test(s.display) && e.parentElement === c && stacked(e)) { const l = q.left - cr.left, r = cr.right - q.right; if (Math.abs(l - r) > 1.5) bad = [l, r, e]; } }
      if (bad) add('안쪽 여백', '왼쪽 ' + half(bad[0]) + ' · 오른쪽 ' + half(bad[1]), bad[2]);
      if ((parseFloat(cs.paddingTop) || 0) > 0 && T < 40 && B < 40 && Math.min(Math.abs(T - B), Math.abs(T2 - B2), Math.abs(T - B2), Math.abs(T2 - B)) > 3) add('안쪽 여백', '위 ' + half(T) + ' · 아래 ' + half(B), c);
      // 글줄: 카드에서 가장 흔한 왼쪽 끝(둘)에서 1~3px만 어긋난 글
      for (const e of c.querySelectorAll('*')) { if (!vis(e) || e.closest('svg,.sr')) continue; if (/center|right|end/.test(getComputedStyle(e).textAlign) || !/[0-9A-Za-z가-힣]/.test(e.textContent)) continue; const q = textLeft(e), pv = e.previousSibling; if (pv && ((pv.nodeType === 3 && pv.nodeValue.trim()) || (pv.nodeType === 1 && vis(pv) && q && R(pv).bottom > q.top + 2 && R(pv).right <= q.left + 1))) continue; if (q && q.left - cr.left < cr.width * 0.45) xs.push([half(q.left - cr.left), e]); }
      const cnt = new Map(); xs.forEach(([x]) => cnt.set(x, (cnt.get(x) || 0) + 1)); const top = [...cnt.entries()].sort((a, b) => b[1] - a[1]).slice(0, 2).filter(x => x[1] >= 3);
      xs.forEach(([x, e]) => { for (const [x0, n0] of top) { const d = Math.abs(x - x0); if (d >= 1 && d <= 3 && (cnt.get(x) || 0) * 3 <= n0) add('글줄', '왼쪽 끝이 ' + x + ' (다른 글은 ' + x0 + ')', e); } }); }
    if (rad.length > 1) { const r0 = mode(rad.map(x => x[0])); rad.forEach(([r, c]) => { if (Math.abs(r - r0) > 0.5 && r < R(c).height / 2 - 1) add('모서리', '둥글기 ' + r + ' (다른 카드는 ' + r0 + ')', c, ''); }); }
    // 6) 나란한 숫자의 소수 자리: 형제 칸 셋 이상이 저마다 % 숫자 하나씩일 때 자릿수가 같아야 함. 문장(30자 넘는 글)은 숫자 칸이 아니라서 안 봄 — 공부 글 속 확인된 숫자(+9.39% 등)를 표기 맞추려고 반올림하면 안 됨 (12/19)
    for (const p of V.querySelectorAll('*')) { if (p.children.length < 3 || !vis(p) || p.closest('svg')) continue; const ds = [], ks = [...p.children].filter(vis);
      for (const k of ks) { const kt = k.textContent || '', m = kt.match(/\d+(?:\.\d+)?%/g); if (!m || m.length !== 1 || kt.replace(/\s+/g, ' ').trim().length > 30) { ds.length = 0; break; } ds.push((m[0].split('.')[1] || '%').length - 1); }
      if (ds.length >= 3 && new Set(ds).size > 1) add('소수 자리', '나란한 숫자의 소수 자리가 다름', p); }
    // 7) 그래프 오른쪽 끝: 그린 것이 그림 칸 오른쪽 끝에 닿아야 옆 칸·단추와 끝이 맞음
    for (const sv of V.querySelectorAll('svg[viewBox]')) { if (!vis(sv)) continue; const r = R(sv); if (r.width < 200) continue; const vb = sv.viewBox.baseVal; let bb; try { bb = sv.getBBox(); } catch (e) { continue; }
      const gap = (vb.x + vb.width - (bb.x + bb.width)) * r.width / vb.width; if (gap > 3) add('그래프 끝', '오른쪽 끝이 ' + half(gap) + 'px 안쪽', sv, sv.getAttribute('aria-label') || ''); }
    // 9) 대비: 글자색과 바탕색(단색일 때만). 큰 글(24px↑, 굵으면 18.7px↑)은 3, 나머지는 4.5
    { const w = document.createTreeWalker(V, NodeFilter.SHOW_TEXT), pairs = new Set();
      for (let t; (t = w.nextNode());) { if (!t.nodeValue.trim()) continue; const pe = t.parentElement; if (!vis(pe) || pe.closest('svg,.sr')) continue; const cs = getComputedStyle(pe), fg = rgb(cs.color); if (!fg || fg.a < 0.99) continue;
        let bg = null, skip = false; for (let x = pe; x; x = x.parentElement) { const s = getComputedStyle(x); if (s.backgroundImage !== 'none' || +s.opacity < 1) { skip = true; break; } const b = rgb(s.backgroundColor); if (b && b.a > 0.98) { bg = b; break; } if (b && b.a > 0.02) { skip = true; break; } }
        if (skip || !bg) continue; const a = lum(fg), b = lum(bg), cr = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05), px = parseFloat(cs.fontSize), big = px >= 24 || (px >= 18.66 && +cs.fontWeight >= 600), need = big ? 3 : 4.5;
        if (cr < need) { const k = cs.color + '|' + bg.r + ',' + bg.g + ',' + bg.b; if (pairs.has(k)) continue; pairs.add(k); add(cr < 3 ? '대비' : '대비 낮음', cr.toFixed(2) + ' (기준 ' + need + ') 글 ' + cs.color.replace(/\s/g, '') + ' · 바탕 rgb(' + bg.r + ',' + bg.g + ',' + bg.b + ')', pe); } } }
    // 10) 목록 줄 높이 (12/13 해기 "이런 줄바꿈 아쉽지 않아?"): 같은 목록의 줄은 높이가 같아야 함. 줄바꿈으로 더 높아진 줄이 열에 하나를 넘으면 걸림, 그 아래는 살펴볼 것
    for (const L of V.querySelectorAll('.rows')) { if (!vis(L)) continue; const rs = [...L.querySelectorAll(':scope > .rowwrap > .rowi')].filter(b => vis(b) && b.querySelector('.l')); if (rs.length < 4) continue;
      const h0 = mode(rs.map(b => Math.round(R(b).height))), tall = rs.filter(b => R(b).height > h0 + 4); if (!tall.length) continue;
      add(tall.length > rs.length * 0.1 ? '목록 줄' : '목록 줄 조금', rs.length + '줄 가운데 ' + tall.length + '줄이 줄바꿈으로 더 높음 (보통 ' + h0 + ' · 이 줄 ' + Math.round(R(tall[0]).height) + ')', tall[0]); }
    // 11) 한 줄이어야 하는 이름표: 더 보기 줄 · 묶음 이름 · 묶음 위 한 줄 설명이 두 줄로 갈리면 걸림
    for (const e of V.querySelectorAll('.rowi .more, .gh > span:first-child, .pacct')) { if (!vis(e) || e.closest('.sr')) continue; const lh = parseFloat(getComputedStyle(e).lineHeight) || parseFloat(getComputedStyle(e).fontSize) * 1.4, q = textLeft(e) || R(e); let n = 1; { const rg = document.createRange(); rg.selectNodeContents(e); const ys = new Set([...rg.getClientRects()].filter(x => x.width > 0).map(x => Math.round(x.top / 4))); n = Math.max(1, ys.size); }
      if (n > 1 && R(e).height > lh * 1.5) add('이름표 줄바꿈', '한 줄이어야 할 이름표가 ' + n + '줄', e); }
    // 12) 영어 그대로: 설명 줄에 번역 안 된 영어 낱말 둘 이상
    for (const e of V.querySelectorAll('.rowi .mini')) { if (!vis(e)) continue; const m = e.textContent.replace(/\u2060/g, '').split(/\s*·\s+/).find(t => /^[A-Za-z][A-Za-z&\/ ]+ [A-Za-z&\/ ]+$/.test(t.trim())); if (m) add('영어 그대로', '번역 안 된 글 "' + txt(m, 30) + '"', e); }
    return out;
  }

  // ⑩ 쓰는 느낌 (2026-12-13 해기 "UX도"): 눌렀을 때의 느낌과 화면 흐름을 숫자로 잼
  //   눌림 표시(:active)가 있는가 · 누를 수 있게 생겼는데 단추가 아닌 것 · 이름 없는 단추 · 누르는 자리끼리 겹침 · 맨 아래 글이 아래 탭에 가림 · 화면 길이(서너 장) · 단추의 파란 글자
  const TAPS = 'button,a[href],[role=button],summary';
  let ACT = null;
  function actives() { if (ACT) return ACT; ACT = []; const walk = rules => { for (const r of rules) { if (r.cssRules && !r.selectorText) { walk(r.cssRules); continue; } if (!r.selectorText || !r.selectorText.includes(':active')) continue; r.selectorText.split(',').forEach(s => { const i = s.indexOf(':active'); if (i < 0) return; const head = s.slice(0, i).trim(), rest = s.slice(i + 7).match(/^(?::[\w-]+(?:\([^)]*\))?)*/)[0]; ACT.push((head || '*') + rest); }); } };
    for (const sh of document.styleSheets) { try { walk(sh.cssRules); } catch (e) {} } return ACT; }
  function ux(root) {
    const out = [], V = root || view(), W = innerWidth, R = e => e.getBoundingClientRect(), seen = new Set();
    const add = (rule, why, e, t) => { const k = rule + '|' + why + '|' + (e ? path(e) : ''); if (seen.has(k) || out.length >= 80) return; seen.add(k); out.push({ rule, why, at: e ? path(e) : '', text: txt(t != null ? t : e && (e.textContent || e.getAttribute('aria-label')), 22) }); };
    const scopes = [V, document.querySelector('header'), document.querySelector('nav')].filter(Boolean), taps = [];
    scopes.forEach(s => s.querySelectorAll(TAPS).forEach(e => { if (vis(e) && !e.closest('.sr') && !e.disabled) taps.push(e); }));
    const A = actives();
    for (const e of taps) {
      // 1) 눌림 표시: 누르는 순간 바뀌는 모습(:active)이 스타일에 있어야 함. 고른 상태(aria-pressed·aria-current)인 것은 이미 눌린 모습이라 뺌
      if (!/true|page/.test(e.getAttribute('aria-pressed') || e.getAttribute('aria-current') || '') && !A.some(s => { try { return e.matches(s); } catch (x) { return false; } })) add('눌림 표시', '눌러도 모습이 안 바뀜', e);
      // 2) 이름 없는 단추
      if (!(e.textContent || '').trim() && !e.getAttribute('aria-label') && !e.getAttribute('title')) add('이름 없음', '읽어 줄 이름이 없는 단추', e, '');
      // 3) 단추 안의 단추
      if (e.parentElement && e.parentElement.closest(TAPS)) add('겹침', '단추 안에 단추', e);
      // 4) 단추의 파란 글자 (오름·내림 색 숫자는 뺌)
      if (!(rgb(getComputedStyle(e).backgroundColor) || { a: 0 }).a) { const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); for (let t; (t = w.nextNode());) { if (!t.nodeValue.trim()) continue; const pe = t.parentElement; if (!vis(pe) || pe.closest('svg,.sr,.pos,.neg,.up,.dn')) continue; const c = rgb(getComputedStyle(pe).color); if (c && c.b > c.r + 70 && c.b > c.g + 25) { add('파란 글자', '단추 글자가 파랑', pe); break; } } }
    }
    // 5) 누르는 자리끼리 겹침 (서로 안팎이 아닌데 4px 넘게 겹침)
    for (let i = 0; i < taps.length; i++) { const a = taps[i], ra = R(a); for (let j = i + 1; j < taps.length; j++) { const b = taps[j]; if (a.contains(b) || b.contains(a)) continue; const rb = R(b), ox = Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left), oy = Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top);
      if (ox > 4 && oy > 4 && getComputedStyle(a).position !== 'fixed' && getComputedStyle(b).position !== 'fixed' && !a.closest('nav') && !b.closest('nav')) add('겹침', '누르는 자리가 ' + Math.round(ox) + '×' + Math.round(oy) + ' 겹침: "' + txt(b.textContent, 10) + '"', a); } }
    // 6) 누를 수 있게 생겼는데(손가락 모양) 단추가 아님
    for (const e of V.querySelectorAll('*')) { if (!vis(e) || e.closest(TAPS + ',label,input,select,textarea,.sr')) continue; if (getComputedStyle(e).cursor !== 'pointer') continue; const p = e.parentElement; if (p && getComputedStyle(p).cursor === 'pointer') continue; if (e.getAttribute('tabindex') != null && e.getAttribute('role')) continue; add('단추 아님', '누르는 곳인데 단추가 아님(읽어 주기·글쇠로 못 누름)', e); }
    // 7) 맨 아래 글이 아래 탭에 가리지 않게: 끝까지 내렸을 때 마지막 내용이 탭 위로 올라와야 함
    { const nav = document.querySelector('nav'); if (nav && vis(nav) && getComputedStyle(nav).position === 'fixed') { const kids = [...V.children].filter(vis), last = kids[kids.length - 1]; if (last) { const lb = R(last).bottom + scrollY, room = document.documentElement.scrollHeight - innerHeight + R(nav).top; if (lb > room + 1) add('아래 가림', '끝까지 내려도 마지막 ' + Math.round(lb - room) + 'px가 아래 탭에 가림', last); } } }
    // 8) 화면 길이: 탭 하나가 화면 네 장(폰 한 장 800)을 넘지 않게
    { const pages = document.documentElement.scrollHeight / 800; if (pages > 4.05) add('화면 길이', '화면 ' + pages.toFixed(1) + '장 (기준 4장)', null, ''); }
    return out;
  }
  // ⑪ 눌러 보기 · 느낌: 펼쳐지는 것을 하나씩 눌러 ① 바로 반응하나 ② 누른 곳 바로 아래에서 펼쳐지나 ③ 누른 줄이 제자리에 있나 ④ 펼친 곳이 화면 안에 보이나 ⑤ 다시 누르면 처음 그대로 접히나
  async function taps(max) {
    max = max || 6; const out = [], sleep = ms => new Promise(r => setTimeout(r, ms)), R = e => e.getBoundingClientRect(), V = view(), seen = new Set();
    const add = (rule, why, name) => { const k = rule + '|' + name; if (seen.has(k)) return; seen.add(k); out.push({ rule, why, at: '', text: name }); };
    const list = () => [...view().querySelectorAll('.rowwrap > .rowi[aria-expanded], .kv > button[aria-expanded], .ehr[aria-expanded]')].filter(vis); let n = 0;
    const kinds = new Map();
    for (let i = 0; i < list().length && n < max; i++) { let b = list()[i]; if (!b || b.getAttribute('aria-expanded') === 'true') continue; const kind = tag(b); if ((kinds.get(kind) || 0) >= 2) continue; kinds.set(kind, (kinds.get(kind) || 0) + 1); n++;
      b.scrollIntoView({ block: 'center' }); await sleep(120);
      const name = txt(b.textContent, 14), solo = !list().some(x => x !== b && x.getAttribute('aria-expanded') === 'true'), top0 = R(b).top, h0 = document.documentElement.scrollHeight, y0 = scrollY; let first = null; const hit = new Set(), t0 = performance.now();
      const mo = new MutationObserver(ms => { if (first == null) first = performance.now() - t0; ms.forEach(m => { m.addedNodes.forEach(x => { if (x.nodeType === 1) hit.add(x); }); if (m.type === 'attributes' && m.target !== b && !b.contains(m.target)) hit.add(m.target); }); });
      mo.observe(V, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden', 'class', 'open', 'style'] });
      b.click(); await sleep(420); mo.disconnect();
      b = list().find(x => txt(x.textContent, 14) === name) || b;
      if (first == null) { add('반응', '눌러도 아무것도 안 바뀜', name); continue; }
      if (first > 100) add('반응', '누르고 ' + Math.round(first) + 'ms 뒤에야 바뀜 (기준 100ms)', name);
      if (b.getAttribute('aria-expanded') !== 'true') { add('반응', '눌렀는데 펼침 상태(aria-expanded)가 안 바뀜', name); continue; }
      const rb = R(b), near = [b.nextElementSibling, (b.closest('.kv') || b).nextElementSibling].filter(x => x && vis(x) && R(x).height > 16), news = near.length ? near : [...hit].filter(x => x.isConnected && vis(x) && R(x).height > 16 && !x.contains(b));
      if (news.length) { const below = news.map(x => R(x)).filter(r => r.top >= rb.top - 1), topN = below.length ? Math.min(...below.map(r => r.top)) : null, host = b.closest('.kv') || b, hb = R(host).bottom;
        if (topN == null) add('펼침 자리', '펼친 내용이 누른 곳 위쪽에서 열림', name);
        else { if (topN - hb > 24) add('펼침 자리', '펼친 내용이 누른 곳에서 ' + Math.round(topN - hb) + 'px 떨어져 열림 (기준 24px)', name);
          const nav = document.querySelector('nav'), floor = nav && vis(nav) ? R(nav).top : innerHeight; if (topN > floor - 48) add('펼침 자리', '펼친 내용이 화면 아래로 가려 안 보임', name); } }
      if (Math.abs(rb.top - top0 - (y0 - scrollY)) > 2 && Math.abs(rb.top - top0) > 2) add('제자리', '누른 줄이 ' + Math.round(rb.top - top0) + 'px 움직임', name);
      b.click(); await sleep(320); b = list().find(x => txt(x.textContent, 14) === name) || b;
      if (b.getAttribute('aria-expanded') === 'true') add('접기', '다시 눌러도 안 접힘', name);
      else if (solo && Math.abs(document.documentElement.scrollHeight - h0) > 2) add('접기', '접은 뒤 화면 길이가 ' + Math.round(document.documentElement.scrollHeight - h0) + 'px 달라짐', name); }
    scrollTo(0, 0); await sleep(60);
    return out;
  }

  const screen = () => { const s = small(); return { wraps: wraps(), overflow: overflow(), smallText: s.fs, smallTap: s.tap, junk: junk() }; };

  // ── 한 화면을 기준대로 다 검사 ── o.refresh: 당겨서 새로 받기도 봄 · o.pre: 검사 전에 돌릴 동작(글로 된 코드) · o.slow: 느린 통신으로 연 화면
  async function check(o) {
    o = o || {}; install();
    const fails = [], warns = [], ex = (a, f) => a.slice(0, 2).map(f).join(' / ');
    const st = await settle(700, 25000), loadMs = st.at, lim = o.slow ? LIM.settleSlow : LIM.settle, shift0 = shiftSum(), sh0 = S.cls.filter(c => c.v >= 0.01);
    if (st.timeout) fails.push('25초가 지나도 화면이 다 채워지지 않음(불러오는 중이 남아 있음)');
    else if (loadMs > lim) fails.push('다 채워지기까지 ' + sec(loadMs) + '초 (기준 ' + sec(lim) + '초)');
    if (shift0 > LIM.shift) fails.push('뜨는 동안 화면이 밀림: 점수 ' + shift0.toFixed(2) + ' (기준 ' + LIM.shift + ') · ' + ex(sh0, c => c.src.join(', ') + ' ' + c.v));
    let preMs = null;
    if (o.pre) { const t0 = performance.now(); try { await (0, eval)(o.pre); } catch (e) { fails.push('검사 전 동작 실패: ' + txt(e && e.message, 80)); } const r = await settle(700, 25000); preMs = Math.round(r.at - t0); if (r.timeout) fails.push('동작 뒤 화면이 다 채워지지 않음'); }
    const scr = screen(), W = scr.wraps, mid = W.filter(x => x.is.some(i => i.startsWith('낱말'))), dot = W.filter(x => x.is.some(i => i.startsWith('줄 끝'))), tail = W.filter(x => x.is.some(i => i.startsWith('마지막')));
    if (mid.length) fails.push('낱말·숫자가 줄 중간에서 갈림 ' + mid.length + '곳: ' + ex(mid, x => x.is.find(i => i.startsWith('낱말'))));
    if (dot.length) fails.push("줄 끝에 '·'만 매달림 " + dot.length + '곳: ' + ex(dot, x => x.is.find(i => i.startsWith('줄 끝'))));
    if (tail.length) warns.push('마지막 줄에 한두 글자만 남음 ' + tail.length + '곳: ' + ex(tail, x => x.is.find(i => i.startsWith('마지막'))));
    if (scr.overflow.length) fails.push('넘치거나 잘린 곳 ' + scr.overflow.length + '곳: ' + ex(scr.overflow, x => x.why + ' [' + x.at + '] ' + (x.text || '')));
    if (scr.junk.length) fails.push('깨진 글 ' + scr.junk.length + '곳: ' + ex(scr.junk, x => x.text));
    if (scr.smallText.length) fails.push('글씨가 ' + LIM.font + 'px보다 작음 ' + scr.smallText.length + '곳: ' + ex(scr.smallText, x => x.px + 'px "' + x.text + '" [' + x.at + ']'));
    if (scr.smallTap.length) fails.push('누르는 자리가 ' + LIM.tap + 'px보다 작음 ' + scr.smallTap.length + '곳: ' + ex(scr.smallTap, x => x.size + ' "' + x.text + '" [' + x.at + ']'));
    // 마감 · 쓰는 느낌: 어긋나면 걸리는 것(굵기·가장자리·간격·소수 자리·그래프 끝·모서리·대비 3 아래·눌림 표시·이름 없는 단추·겹침·단추 아님·아래 가림·글줄)과 살펴볼 것(안쪽 여백·대비 3~4.5·화면 길이·파란 글자·목록 줄 조금·영어 그대로). 목록 줄(열에 하나 넘게 줄바꿈으로 높아짐)·이름표 줄바꿈도 걸림
    const FIN_SOFT = /^(안쪽 여백|대비 낮음|화면 길이|파란 글자|목록 줄 조금|영어 그대로)$/, finAll = finish().concat(ux()), finBy = {};
    finAll.forEach(x => (finBy[x.rule] = finBy[x.rule] || []).push(x));
    Object.keys(finBy).forEach(k => { const a = finBy[k], msg = '마감 · ' + k + ' ' + a.length + '곳: ' + ex(a, x => x.why + (x.at ? ' [' + x.at + ']' : '') + (x.text ? ' "' + x.text + '"' : '')); (FIN_SOFT.test(k) ? warns : fails).push(msg); });
    const lt = await late(2500);
    // 접힌 칸(▸ 자세히 보기 같은 것)을 다 펼친 상태에서도 줄바꿈·넘침·깨진 글·작은 글씨를 한 번 더 봄
    let opened = 0;
    if (!o.noOpen) { const dd = [...view().querySelectorAll('details:not([open])')].filter(d => vis(d)).slice(0, 40); opened = dd.length;
      if (opened) { const nl = S.long.length, nf = S.loaf.length; dd.forEach(d => { d.open = true; }); await settle(500, 12000); const s2 = screen(), W2 = s2.wraps, has = (a, x) => a.some(y => y.text === x.text && y.at === x.at), P = '펼쳤을 때 ';
        const mid2 = W2.filter(x => x.is.some(i => i.startsWith('낱말')) && !has(mid, x)), dot2 = W2.filter(x => x.is.some(i => i.startsWith('줄 끝')) && !has(dot, x)), of2 = s2.overflow.filter(x => !scr.overflow.some(y => y.at === x.at && y.text === x.text)), fs2 = s2.smallText.filter(x => !scr.smallText.some(y => y.at === x.at && y.text === x.text)), tp2 = s2.smallTap.filter(x => !scr.smallTap.some(y => y.at === x.at && y.text === x.text));
        if (mid2.length) fails.push(P + '낱말·숫자가 줄 중간에서 갈림 ' + mid2.length + '곳: ' + ex(mid2, x => x.is.find(i => i.startsWith('낱말'))));
        if (dot2.length) fails.push(P + "줄 끝에 '·'만 매달림 " + dot2.length + '곳: ' + ex(dot2, x => x.is.find(i => i.startsWith('줄 끝'))));
        if (of2.length) fails.push(P + '넘치거나 잘린 곳 ' + of2.length + '곳: ' + ex(of2, x => x.why + ' [' + x.at + '] ' + (x.text || '')));
        if (s2.junk.length > scr.junk.length) fails.push(P + '깨진 글: ' + ex(s2.junk, x => x.text));
        if (fs2.length) fails.push(P + '글씨가 ' + LIM.font + 'px보다 작음 ' + fs2.length + '곳: ' + ex(fs2, x => x.px + 'px "' + x.text + '" [' + x.at + ']'));
        if (tp2.length) fails.push(P + '누르는 자리가 ' + LIM.tap + 'px보다 작음 ' + tp2.length + '곳: ' + ex(tp2, x => x.size + ' "' + x.text + '" [' + x.at + ']'));
        dd.forEach(d => { d.open = false; }); await settle(300, 5000); S.long.splice(nl); S.loaf.splice(nf); } }   // 한꺼번에 펼치느라 생긴 긴 작업은 세지 않음(사람은 하나씩 펼침)
    if (lt.n) fails.push('다 뜬 뒤에도 저절로 바뀜 ' + lt.n + '곳: ' + ex(lt.changes, c => c.kind + ' [' + c.at + '] ' + c.from + ' → ' + c.to));
    if (lt.moved.length) fails.push('다 뜬 뒤에 칸이 밀림 ' + lt.moved.length + '곳: ' + ex(lt.moved, m => m.at + ' ' + m.dy + 'px'));
    // 눌러 보기(o.press = 눌러 볼 줄 수, 0이면 안 함): 펼친 줄·물길 칸 안의 깨진 글·넘침·끝나지 않는 불러오기
    let pr = null;
    if (o.press) { const nl2 = S.long.length, nf2 = S.loaf.length; pr = await press(o.press); await settle(300, 5000); S.long.splice(nl2); S.loaf.splice(nf2);
      if (pr.junk.length) fails.push('눌러서 펼쳤을 때 깨진 글 ' + pr.junk.length + '곳: ' + pr.junk.slice(0, 3).join(' / '));
      if (pr.overflow.length) fails.push('눌러서 펼쳤을 때 넘치거나 잘림 ' + pr.overflow.length + '곳: ' + pr.overflow.slice(0, 2).join(' / '));
      if (pr.stuck.length) fails.push("눌러서 펼쳤는데 6초가 지나도 '불러오는 중' " + pr.stuck.length + '곳: ' + pr.stuck.slice(0, 3).join(', '));
      if (pr.wraps.length) fails.push('눌러서 펼쳤을 때 줄바꿈 ' + pr.wraps.length + '곳: ' + pr.wraps.slice(0, 2).join(' / '));
      const tp = await taps(6); await settle(300, 5000); S.long.splice(nl2); S.loaf.splice(nf2);
      if (tp.length) fails.push('눌렀을 때 느낌 ' + tp.length + '곳: ' + ex(tp, x => x.rule + ' · ' + x.why + ' "' + x.text + '"')); }
    let rf = null;
    if (o.refresh) { rf = await refresh(3000);
      if (rf.err) fails.push('새로 받기: ' + rf.err);
      else { if (rf.ms > LIM.refresh) fails.push('새로 받기가 ' + sec(rf.ms) + '초 걸림 (기준 ' + sec(LIM.refresh) + '초)');
        if (rf.lateAfterSwap) fails.push('새로 받은 뒤에 바뀜 ' + rf.lateAfterSwap + '곳: ' + ex(rf.changes, c => c.kind + ' [' + c.at + '] ' + c.from + ' → ' + c.to));
        if (rf.moved.length) fails.push('새로 받은 뒤에 칸이 밀림 ' + rf.moved.length + '곳: ' + ex(rf.moved, m => m.at + ' ' + m.dy + 'px'));
        if (rf.views !== 1) fails.push('새로 받은 뒤 화면 틀이 ' + rf.views + '개 남음'); } }
    const pf = perf(), bad = pf.slow.filter(r => r.ms >= LIM.req), meh = pf.slow.filter(r => r.ms < LIM.req);
    if (S.junkSeen.length) fails.push('잠깐이라도 깨진 글이 찍힘 ' + S.junkSeen.length + '곳: ' + ex(S.junkSeen, x => '"' + x.text + '" [' + x.at + ']'));
    if (pf.errors.length) fails.push('오류 ' + pf.errors.length + '건: ' + ex(pf.errors, x => x));
    if (pf.failed.length) fails.push('실패한 요청 ' + pf.failed.length + '개: ' + ex(pf.failed, r => r.st + ' ' + r.u));
    const lw = pf.longTasks.where ? ' · 어디: ' + pf.longTasks.where : '';
    if (pf.longTasks.over) fails.push('화면이 멈춘 듯한 긴 작업 ' + pf.longTasks.over + '번 (가장 긴 ' + pf.longTasks.max + 'ms, 기준 ' + LIM.long + 'ms)' + lw);
    else if (pf.longTasks.max >= 100) warns.push('긴 작업 ' + pf.longTasks.max + 'ms (폰은 컴퓨터보다 몇 배 느림)' + lw);
    if (bad.length) fails.push('느린 요청 ' + bad.length + '개: ' + ex(bad, r => sec(r.ms) + '초 ' + r.u));
    if (meh.length) warns.push('0.8초 넘는 요청 ' + meh.length + '개: ' + ex(meh, r => sec(r.ms) + '초 ' + r.u));
    return { ok: !fails.length, fails, warns, nums: { finish: finAll.length, loadMs, shift: shift0, preMs, opened, pressed: pr ? pr.rows + pr.tiles : null, refreshMs: rf && rf.ms, requests: pf.requests, kb: pf.totalKb, longMax: pf.longTasks.max, htmlMs: pf.html.ms }, lim: LIM };
  }

  // 주소에 ?verify= 가 있으면 읽히자마자 모으기 시작. &slow=300 이면 통신도 늦춤
  try { if (/[?&]verify=/.test(location.search)) { install(); const m = location.search.match(/[?&]slow=(\d+)/); if (m && +m[1] > 0) slow(+m[1]); } } catch (e) {}
  return { LIM, install, settle, wraps, overflow, small, junk, late, refresh, perf, screen, slow, tab, cold, forget, press, finish, ux, taps, check, seen: () => S.junkSeen };
})();
