// 불기둥 챔피언 마지막 검증 (개발용 · 앱은 이 파일을 부르지 않는다)
// 2026-12-03 해기: "내릴 때마다 '미너비니 추천 A 25' 이런 게 바뀌는 곳이 생겨. 마지막 검증 단계가 있어야 할 것 같아. 느리거나 그런 것도 체크하고."
// 쓰는 법(Aside 등 브라우저 도구에서, 폰 너비 360으로): 화면을 연 뒤 이 파일을 넣고
//   TTV.install()            오류·긴 작업·화면 밀림을 모으기 시작
//   await TTV.settle()       화면이 다 채워질 때까지 기다림 → 걸린 시간(ms)
//   TTV.screen()             지금 화면 검사: 줄바꿈·넘침·작은 글씨·누르는 자리·깨진 글
//   await TTV.late(2500)     그 뒤 2.5초 동안 저절로 바뀌는 곳(글·자리)
//   await TTV.refresh()      당겨서 새로 받기를 돌리고, 바꿔 끼운 뒤 바뀌는 곳
//   TTV.perf()               느린 요청·긴 작업·오류·화면 밀림 점수
//   TTV.slow(300); await TTV.tab('tWatch')   통신을 요청마다 0.3초 늦추고 탭이 다 뜨는 시간 재기 (끝나면 TTV.slow(0))
// 전체 순서와 기준은 trend-design 스킬의 '마지막 검증' 칸에 있다.
window.TTV = (() => {
  const S = { err: [], long: [], cls: [], t0: performance.now(), on: false };
  const vis = e => { if (!e || !e.getBoundingClientRect) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const view = () => [...document.querySelectorAll('#view')].find(vis) || document.body;
  const tag = e => { if (!e || !e.tagName) return ''; const c = (typeof e.className === 'string' ? e.className : '').trim().split(/\s+/).filter(Boolean).slice(0, 2).join('.'); return e.tagName.toLowerCase() + (c ? '.' + c : ''); };
  const path = e => { const a = []; for (let x = e; x && x.id !== 'view' && x !== document.body && a.length < 3; x = x.parentElement) a.unshift(tag(x)); return a.join(' > '); };
  const txt = (s, n = 40) => String(s || '').replace(/\s+/g, ' ').trim().slice(0, n);

  function install() {
    if (S.on) return; S.on = true;
    addEventListener('error', e => S.err.push(txt(e.message, 120)));
    addEventListener('unhandledrejection', e => S.err.push('약속 실패: ' + txt(e.reason && (e.reason.message || e.reason), 120)));
    const ce = console.error; console.error = (...a) => { S.err.push('console.error: ' + txt(a.map(x => (x && x.message) || x).join(' '), 120)); ce.apply(console, a); };
    try { new PerformanceObserver(l => { for (const e of l.getEntries()) S.long.push(Math.round(e.duration)); }).observe({ type: 'longtask', buffered: true }); } catch (e) {}
    try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) S.cls.push({ v: +e.value.toFixed(4), t: Math.round(e.startTime), src: (e.sources || []).slice(0, 2).map(s => path(s.node && s.node.nodeType === 1 ? s.node : s.node && s.node.parentElement)) }); }).observe({ type: 'layout-shift', buffered: true }); } catch (e) {}
  }

  // 화면이 다 채워질 때까지: '불러오는 중' 표시가 없고, 화면이 quiet(ms) 동안 안 바뀜. 걸린 시간을 돌려줌
  function settle(quiet = 600, max = 20000) {
    return new Promise(res => { const t0 = performance.now(); let last = performance.now();
      const mo = new MutationObserver(() => { last = performance.now(); }); mo.observe(document.body, { subtree: true, childList: true, characterData: true });
      const iv = setInterval(() => { const now = performance.now(), busy = !!view().querySelector('.loading,[data-wait]');
        if ((!busy && now - last >= quiet) || now - t0 > max) { clearInterval(iv); mo.disconnect(); res({ ms: Math.round(last - t0), timeout: now - t0 > max, loading: busy }); } }, 60); });
  }

  // ① 줄바꿈: 낱말·숫자가 중간에 갈림 / 줄 끝에 '·'만 매달림 / 마지막 줄에 한두 글자
  function wraps() {
    const out = [], w = document.createTreeWalker(view(), NodeFilter.SHOW_TEXT);
    for (let t; (t = w.nextNode());) {
      const s = t.nodeValue; if (!s || s.trim().length < 2) continue; const pe = t.parentElement; if (!vis(pe)) continue;
      const rg = document.createRange(), tops = [];
      for (let i = 0; i < s.length; i++) { rg.setStart(t, i); rg.setEnd(t, i + 1); const rc = rg.getClientRects()[0]; tops.push(rc ? Math.round(rc.top) : null); }
      const is = [];
      for (let i = 1; i < s.length; i++) {
        if (tops[i] == null || tops[i - 1] == null || Math.abs(tops[i] - tops[i - 1]) < 6) continue;
        const a = s[i - 1], b = s[i];
        if (/[0-9A-Za-z가-힣.,%+\-$]/.test(a) && /[0-9A-Za-z가-힣.,%]/.test(b)) is.push('낱말 중간: …' + s.slice(Math.max(0, i - 8), i) + '|' + s.slice(i, i + 6));
        let j = i - 1; while (j >= 0 && /[\s ⁠]/.test(s[j])) j--; if (j >= 0 && s[j] === '·') is.push("줄 끝 '·': …" + s.slice(Math.max(0, j - 10), j + 1) + ' ↵ ' + s.slice(i, i + 8));
      }
      const tp = tops.filter(x => x != null); if (tp.length && tp[tp.length - 1] - tp[0] > 6) { const n = tp.filter(x => x === tp[tp.length - 1]).length, tail = s.slice(s.length - n).trim(); if (tail.length > 0 && tail.length <= 2) is.push('마지막 줄 ' + tail.length + '글자: …' + s.slice(-12)); }
      if (is.length) out.push({ at: path(pe), text: txt(s), is });
    }
    return out;
  }

  // ② 넘침·잘림: 화면이 옆으로 밀림 / 글이 '…'로 잘림 / 칸 밖으로 삐져나감
  function overflow() {
    const out = [], W = innerWidth, V = view();
    if (document.documentElement.scrollWidth > W + 1) out.push({ at: 'html', why: `화면이 옆으로 ${document.documentElement.scrollWidth - W}px 넘침` });
    for (const e of V.querySelectorAll('*')) { if (!vis(e)) continue; const cs = getComputedStyle(e), r = e.getBoundingClientRect();
      if (r.right > W + 1 && r.left < W && cs.position !== 'fixed' && !e.closest('.fbar,[data-scrollx]')) out.push({ at: path(e), why: `오른쪽으로 ${Math.round(r.right - W)}px 삐져나감`, text: txt(e.textContent, 24) });
      if (e.children.length === 0 && e.scrollWidth > e.clientWidth + 1 && /hidden|clip/.test(cs.overflowX) && e.textContent.trim()) out.push({ at: path(e), why: cs.textOverflow === 'ellipsis' ? "글이 '…'로 잘림" : '글이 잘림', text: txt(e.textContent, 30) }); }
    return out.slice(0, 30);
  }

  // ③ 작은 글씨(15px 미만 본문, 12px 미만은 무조건) · 누르는 자리(44px 미만)
  function small() {
    const fs = [], tap = [], seen = new Set(), V = view();
    const w = document.createTreeWalker(V, NodeFilter.SHOW_TEXT);
    for (let t; (t = w.nextNode());) { if (!t.nodeValue.trim()) continue; const pe = t.parentElement; if (!vis(pe) || seen.has(pe)) continue; seen.add(pe); const px = parseFloat(getComputedStyle(pe).fontSize); if (px < 13) fs.push({ at: path(pe), px, text: txt(pe.textContent, 24) }); }
    for (const e of V.querySelectorAll('button,a[href],[role=button],summary,input,select')) { if (!vis(e)) continue; let r = e.getBoundingClientRect(); const af = getComputedStyle(e, '::after');
      let w2 = r.width, h2 = r.height; if (af && af.content !== 'none' && af.position === 'absolute') { w2 = Math.max(w2, parseFloat(af.width) || 0); h2 = Math.max(h2, parseFloat(af.height) || 0); }   // 누르는 자리만 넓힌 것(::after)
      if (Math.min(w2, h2) < 40) tap.push({ at: path(e), size: Math.round(w2) + '×' + Math.round(h2), text: txt(e.textContent || e.getAttribute('aria-label'), 20) }); }
    return { fs: fs.slice(0, 20), tap: tap.slice(0, 20) };
  }

  // ④ 깨진 글: undefined·null·NaN 같은 글이 화면에 보임
  function junk() {
    const out = [], w = document.createTreeWalker(view(), NodeFilter.SHOW_TEXT);
    for (let t; (t = w.nextNode());) { const s = t.nodeValue; if (!vis(t.parentElement)) continue; const m = s.match(/\b(undefined|null|NaN|Infinity)\b|\[object |\$\{|%null|null%/); if (m) out.push({ at: path(t.parentElement), text: txt(s, 50) }); }
    return out;
  }

  // ⑤ 저절로 바뀌는 곳: ms 동안 보이는 화면에서 글이 바뀌거나 칸이 생기고 없어지거나 자리가 밀린 곳
  function late(ms = 2500, V = view()) {
    return new Promise(res => { const ch = [], pos = new Map(), key = [...V.querySelectorAll('.grp,.card,.rows,.fbar,.hcard,.srch,.rowwrap')].filter(vis).slice(0, 80);
      for (const e of key) pos.set(e, Math.round(e.getBoundingClientRect().top + scrollY));
      const mo = new MutationObserver(L => { for (const m of L) { const host = m.target.nodeType === 1 ? m.target : m.target.parentElement; if (!host || !V.contains(host) && host !== V) continue;
        if (m.type === 'characterData') ch.push({ kind: '글 바뀜', at: path(host), from: txt(m.oldValue, 30), to: txt(m.target.nodeValue, 30) });
        else if (m.type === 'childList') { const add = [...m.addedNodes].filter(n => n.nodeType === 1 || (n.nodeType === 3 && n.nodeValue.trim())), rem = [...m.removedNodes].filter(n => n.nodeType === 1 || (n.nodeType === 3 && n.nodeValue.trim()));
          if (add.length || rem.length) ch.push({ kind: rem.length && add.length ? '바꿔 넣음' : add.length ? '새로 생김' : '없어짐', at: path(host), from: txt(rem.map(n => n.textContent).join(' '), 30), to: txt(add.map(n => n.textContent).join(' '), 30) }); } } });
      mo.observe(V, { subtree: true, childList: true, characterData: true, characterDataOldValue: true });
      setTimeout(() => { mo.disconnect(); const moved = []; for (const [e, y] of pos) { if (!e.isConnected) continue; const y2 = Math.round(e.getBoundingClientRect().top + scrollY); if (Math.abs(y2 - y) > 2) moved.push({ at: path(e), dy: y2 - y, text: txt(e.textContent, 20) }); }
        res({ n: ch.length, changes: ch.slice(0, 25), moved: moved.slice(0, 12) }); }, ms); });
  }

  // ⑥ 당겨서 새로 받기: 걸린 시간, 그리고 바꿔 끼운 뒤에 바뀌는 곳(있으면 안 됨)
  async function refresh(after = 3000) {
    if (typeof softRefresh !== 'function') return { err: 'softRefresh 없음' };
    scrollTo(0, 0); const before = txt(view().textContent, 100000), t0 = performance.now();
    try { for (const k in QC) delete QC[k]; MKT = null; AGP = null; WDEP = null; FUND2 = null; HIST = null; FLP = FPP = FLL = FSP = null; watch.pt = 0; } catch (e) {}
    await softRefresh(); const ms = Math.round(performance.now() - t0), same = txt(view().textContent, 100000) === before;
    const l = await late(after);
    return { ms, sameText: same, lateAfterSwap: l.n, changes: l.changes, moved: l.moved, views: document.querySelectorAll('#view').length };
  }

  // ⑦ 속도·오류: 느린 요청, 긴 작업, 오류, 화면 밀림 점수
  function perf() {
    const R = performance.getEntriesByType('resource').map(e => ({ u: e.name.replace(location.origin, '').replace(/\?.*$/, '').slice(-50), ms: Math.round(e.duration), kb: Math.round((e.transferSize || 0) / 1024), st: e.responseStatus || 0 }));
    const nav = performance.getEntriesByType('navigation')[0] || {};
    return { requests: R.length, slow: R.filter(r => r.ms >= 800).sort((a, b) => b.ms - a.ms).slice(0, 8), failed: R.filter(r => r.st >= 400), totalKb: R.reduce((a, r) => a + r.kb, 0),
      html: { ms: Math.round(nav.responseEnd || 0), kb: Math.round((nav.transferSize || 0) / 1024), dom: Math.round(nav.domContentLoadedEventEnd || 0) },
      longTasks: { n: S.long.length, max: Math.max(0, ...S.long), over200: S.long.filter(x => x >= 200).length }, shift: +S.cls.reduce((a, c) => a + c.v, 0).toFixed(3), shifts: S.cls.filter(c => c.v >= 0.01).slice(0, 8), errors: S.err.slice(0, 10) };
  }

  // ⑧ 느린 통신 흉내: 받아 오는 요청마다 ms씩 늦춤(폰 통신처럼). 요청이 줄줄이 이어진 화면일수록 크게 느려져서, 어디가 느린지 드러남. slow(0)이면 되돌림
  let F0 = null;
  function slow(ms = 300) { if (!F0) F0 = window.fetch.bind(window); window.fetch = ms > 0 ? (...a) => new Promise(r => setTimeout(r, ms)).then(() => F0(...a)) : F0; return ms; }
  // 탭을 눌러 다 채워질 때까지 걸린 시간 (id: tToday·tFlow·tHome·tMkt·tWatch·tMine)
  async function tab(id) { const b = document.getElementById(id); if (!b) return { err: 'no tab ' + id }; const t0 = performance.now(); b.click(); const r = await settle(600, 25000); return { ms: Math.round(performance.now() - t0 - 600), timeout: r.timeout }; }
  const screen = () => { const s = small(); return { wraps: wraps(), overflow: overflow(), smallText: s.fs, smallTap: s.tap, junk: junk() }; };
  return { install, settle, wraps, overflow, small, junk, late, refresh, perf, screen, slow, tab };
})();
