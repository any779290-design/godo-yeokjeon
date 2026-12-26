/* 고도역전 v2 프런트엔드 — 데이터: window.__GR_SNAPSHOT__ (GenRank.com API v2 스냅샷) */
(function () {
  'use strict';
  var S = window.__GR_SNAPSHOT__;
  if (!S) return;
  var P = window.__GR_PRESETS__ || [];
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var state = { mode: 'ai', ai: null, selected: '아차산', cond: (P[0] && P[0].id) || 'beginner', live: false, demo: null };
  var CAT_URL = 'https://www.genrank.com/ko-kr/c/places-travel-mountains';
  var PARKS_URL = 'https://www.genrank.com/ko-kr/c/places-travel-parks';
  var WEATHER_URL = 'https://www.weather.go.kr/w/weather/forecast/short-term.do';
  var KNPS_URL = 'https://www.knps.or.kr/front/portal/visit/visitCourseMain.do';
  var LS = { ck: 'godo.checklist.v1', locker: 'godo.locker.v1' };

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]; }); }
  function num(v, d) { var dd = (d == null ? 1 : d); return Number(v).toLocaleString('ko-KR', { minimumFractionDigits: dd, maximumFractionDigits: dd }); }
  function elevText(m) { return num(m.elevation_m, 1).replace(/\.0$/, '') + ' m'; }
  function scoreText(m) { return Number(m.score).toFixed(1); }
  function mountains() { return S.mountains; }
  function elevated() { return S.mountains.filter(function (m) { return m.is_mountain; }); }
  function byName(n) { return S.mountains.filter(function (m) { return m.name === n; })[0] || null; }
  function surfs() { return S.meta.surfaces; }
  function metaWk() { return (S.meta && S.meta.week_label) || '2026-53'; }
  function metaEd() { return (S.meta && S.meta.edition_date) || '2026-12-27'; }
  function surfLabel(id) { var s = surfs().filter(function (x) { return x.id === id; })[0]; return s ? s.name : id; }
  function mwText() {
    var mw = (S.meta && S.meta.matrix_window) || {};
    return (mw.from_week && mw.to_week) ? (mw.from_week + '~' + String(mw.to_week).slice(-2)) : '최근 4주';
  }
  function aiFirst() { return S.mountains.slice().sort(function (a, b) { return a.rank - b.rank; })[0]; }
  function toast(msg) {
    var t = $('#toast'); if (!t) { t = document.createElement('div'); t.id = 'toast'; document.body.appendChild(t); }
    t.textContent = msg; t.classList.add('show');
    clearTimeout(toast._t); toast._t = setTimeout(function () { t.classList.remove('show'); }, 2800);
  }
  function store(key, val) { try { if (val === undefined) { var v = localStorage.getItem(key); return v ? JSON.parse(v) : null; } localStorage.setItem(key, JSON.stringify(val)); } catch (e) { return null; } }

  /* ---------- estimates (해발 기준 거친 추정) ---------- */
  function estMinutes(m) { return Math.round((Number(m.elevation_m) * 0.2 + 20) / 5) * 5; }
  function fmtMin(mins) { var h = Math.floor(mins / 60), mm = mins % 60; if (h && mm) return '약 ' + h + '시간 ' + mm + '분'; if (h) return '약 ' + h + '시간'; return '약 ' + mm + '분'; }
  function levelOf(m) { var x = Number(m.elevation_m); if (x < 400) return ['1', '여유 · 왕초보']; if (x < 800) return ['2', '보통 · 반나절']; if (x < 1200) return ['3', '힘듦 · 하루']; return ['4', '산악 · 긴 하루']; }
  function consensus(m) {
    var c = m.mentions_4w; if (!c) return null;
    var tot = 0, top = null, nz = 0;
    surfs().forEach(function (s) { var v = c[s.id] || 0; tot += v; if (v > 0) nz++; if (!top || v > c[top]) top = s.id; });
    if (!tot) return null;
    return { total: tot, nz: nz, top_id: top, top_v: c[top], share: Math.round(c[top] / tot * 100) };
  }
  function checklistItems(m) {
    var x = Number(m.elevation_m), items = [];
    items.push(['water', x >= 1000 ? '물 1 L 이상' : '물 500 ml 이상']);
    items.push(['food', '간식 (에너지바·김밥 등)']);
    items.push(['shoes', '바닥이 닿는 신발 (운동화·등산화)']);
    items.push(['power', '보조배터리 (지도·조명 겸용)']);
    if (x >= 800) items.push(['jacket', '방풍·보온 겉옷']);
    if (x >= 1000) items.push(['light', '손전등 또는 헤드랜턴']);
    items.push(['winter_ice', '아이젠 (겨울 눈·얼음 대비)']);
    items.push(['winter_glove', '장갑·모자']);
    return items;
  }
  function ctaLinks(m) {
    var q = encodeURIComponent(m.name + ' 등산로');
    return [
      ['https://map.naver.com/p/search/' + q, '네이버지도에서 들머리·등산로 찾기', '지도'],
      ['https://www.google.com/maps/search/?api=1&query=' + q, '구글 지도에서 보기', '지도'],
      [WEATHER_URL, '기상청 단기예보로 산행 날씨 확인', '기상청'],
      [KNPS_URL, '국립공원공단 산행 코스 안내', '국립공원']
    ];
  }
  function ctaHtml(m) {
    var links = ctaLinks(m).map(function (c) { return '<a class="cta" href="' + esc(c[0]) + '" target="_blank" rel="noopener"><b>' + esc(c[1]) + '</b><span>' + esc(c[2]) + '</span></a>'; }).join('');
    links += '<a class="cta" href="' + esc(m.genrank_url) + '" target="_blank" rel="noopener"><b>GenRank.com에서 ' + esc(m.name) + ' 보기</b><span>GenRank</span></a>';
    links += '<a class="cta" href="' + esc(m.elevation_source_url) + '" target="_blank" rel="noopener"><b>해발고도 출처 보기</b><span>공공데이터</span></a>';
    return '<div class="cta-grid">' + links + '</div>';
  }

  /* ---------- condition presets & VS ---------- */
  function curPreset() { return P.filter(function (p) { return p.id === state.cond; })[0] || P[0]; }
  function profileSvg(ai, pick) {
    var maxE = Math.ceil(Math.max.apply(null, elevated().map(function (m) { return m.elevation_m; })) / 500) * 500;
    var W = 760, H = 260, base = 228, top = 34;
    function hh(m) { return Math.max(6, Number(m.elevation_m) / maxE * (base - top)); }
    function tri(cx, h, cls) { return '<polygon class="' + cls + '" points="' + (cx - 150) + ',' + base + ' ' + cx + ',' + (base - h).toFixed(1) + ' ' + (cx + 150) + ',' + base + '"></polygon>'; }
    var grid = '';
    for (var g = 500; g <= maxE; g += 500) {
      var y = base - g / maxE * (base - top);
      grid += '<line class="gl" x1="24" y1="' + y.toFixed(1) + '" x2="' + (W - 24) + '" y2="' + y.toFixed(1) + '"></line><text class="gx" x="28" y="' + (y - 4).toFixed(1) + '">' + g.toLocaleString('ko-KR') + ' m</text>';
    }
    var ah = hh(ai), ph = hh(pick), ay = base - ah, py = base - ph;
    return '<svg class="profile" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="고도 단면 비교: ' + esc(ai.name) + ' ' + num(ai.elevation_m, 1) + ' m 대 ' + esc(pick.name) + ' ' + num(pick.elevation_m, 1) + ' m">' +
      grid + '<line class="base" x1="24" y1="' + base + '" x2="' + (W - 24) + '" y2="' + base + '"></line>' +
      tri(190, ah, 'tri-ai') + tri(570, ph, 'tri-me') +
      '<text class="pk-n" x="190" y="' + (ay - 26).toFixed(1) + '" text-anchor="middle">' + esc(ai.name) + '</text>' +
      '<text class="pk-e ai" x="190" y="' + (ay - 6).toFixed(1) + '" text-anchor="middle">' + num(ai.elevation_m, 1) + ' m · AI ' + ai.rank + '위</text>' +
      '<text class="pk-n" x="570" y="' + (py - 26).toFixed(1) + '" text-anchor="middle">' + esc(pick.name) + '</text>' +
      '<text class="pk-e me" x="570" y="' + (py - 6).toFixed(1) + '" text-anchor="middle">' + num(pick.elevation_m, 1) + ' m · AI ' + pick.rank + '위</text>' +
      '<text class="axis" x="' + (W / 2) + '" y="' + (H - 8) + '" text-anchor="middle">같은 눈금 · 0 ~ ' + maxE.toLocaleString('ko-KR') + ' m</text></svg>';
  }
  function vsEmptyHtml(p) {
    return '<div class="vs" data-cond="' + esc(p.id) + '"><div class="vs-empty"><p><b>조건에 맞는 산이 없습니다.</b></p><p>다른 조건을 고르거나 조건을 초기화하세요.</p><button type="button" data-reset-cond>조건 초기화</button></div></div>';
  }
  function vsHtml(p) {
    if (!p.pick) return vsEmptyHtml(p);
    var ai = byName(p.ai), pick = byName(p.pick);
    if (!pick) return vsEmptyHtml(p);
    var cands = p.cands.map(byName).filter(Boolean);
    var eln = elevated().length;
    var candRows = cands.map(function (m, i) {
      return '<li class="cand' + (m.name === pick.name ? ' sel' : '') + '"><a href="#board" data-jump="' + esc(m.name) + '"><span class="ci tnum">' + (i + 1) + '</span><b>' + esc(m.name) + '</b><span class="ce tnum">해발 ' + elevText(m) + '</span><span class="cr tnum">AI ' + m.rank + '위</span><span class="ct tnum">' + fmtMin(estMinutes(m)) + '</span></a></li>';
    }).join('');
    var verdict = p.match
      ? 'AI가 맞혔습니다 — 이 조건에서도 AI 1순위 <b>' + esc(ai.name) + '</b>이(가) 1순위입니다.'
      : '뒤집힘 — AI 1순위 <b>' + esc(ai.name) + '</b>(' + num(ai.elevation_m, 1) + ' m)을(를) 밀어내고, 조건에 맞는 ' + cands.length + '곳 중 <b>' + esc(pick.name) + '</b>이(가) 1순위로 올라옵니다.';
    var c = ctaLinks(pick);
    var cta = '<a class="cta sm" href="' + esc(c[0][0]) + '" target="_blank" rel="noopener"><b>네이버지도</b><span>들머리 찾기</span></a>' +
      '<a class="cta sm" href="' + esc(c[1][0]) + '" target="_blank" rel="noopener"><b>구글 지도</b><span>들머리 찾기</span></a>' +
      '<a class="cta sm" href="' + WEATHER_URL + '" target="_blank" rel="noopener"><b>기상청</b><span>산행 날씨</span></a>' +
      '<a class="cta sm" href="' + esc(pick.genrank_url) + '" target="_blank" rel="noopener"><b>GenRank.com</b><span>' + esc(pick.name) + ' 페이지</span></a>';
    return '<div class="vs" data-cond="' + esc(p.id) + '">' +
      '<div class="vs-head"><p class="vs-rule"><span class="lab">내 조건</span> <b>' + esc(p.chip) + '</b> — ' + esc(p.rule) + '</p><p class="vs-count">조건에 맞는 산 <b>' + cands.length + '곳</b> · ' + esc(metaWk()) + '주</p></div>' +
      '<div class="vs-grid">' +
      '<article class="vs-card ai"><p class="vs-k">AI 추천 1순위 · GenRank.com 산 및 등산로 ' + ai.rank + '위</p><h3>' + esc(ai.name) + '</h3><p class="vs-elev tnum">' + num(ai.elevation_m, 1) + ' m' + (ai.peak ? ' · ' + esc(ai.peak) : '') + '</p>' +
      '<p class="vs-line"><span>GenRank 점수</span><b class="tnum">' + scoreText(ai) + '</b></p><p class="vs-line"><span>고도 순위</span><b class="tnum">' + eln + '곳 중 ' + ai.elevation_rank + '위</b></p><p class="vs-line"><span>예상 왕복</span><b>' + fmtMin(estMinutes(ai)) + '</b></p>' +
      '<a class="gr-link" href="' + esc(ai.genrank_url) + '" target="_blank" rel="noopener">GenRank.com에서 ' + esc(ai.name) + ' 보기 ↗</a></article>' +
      '<div class="vs-mid"><span>VS</span><em class="' + (p.match ? 'same' : '') + '">' + (p.match ? '일치' : '뒤집힘') + '</em></div>' +
      '<article class="vs-card me"><p class="vs-k">내 조건 1순위 · 공식 해발고도로 거른 결과</p><h3>' + esc(pick.name) + '</h3><p class="vs-elev tnum">' + num(pick.elevation_m, 1) + ' m' + (pick.peak ? ' · ' + esc(pick.peak) : '') + '</p>' +
      '<p class="vs-line"><span>GenRank 순위</span><b class="tnum">' + pick.rank + '위 · ' + scoreText(pick) + '점</b></p><p class="vs-line"><span>고도 순위</span><b class="tnum">' + eln + '곳 중 ' + pick.elevation_rank + '위</b></p><p class="vs-line"><span>예상 왕복</span><b>' + fmtMin(estMinutes(pick)) + ' <small>(추정)</small></b></p>' +
      '<a class="gr-link" href="' + esc(pick.genrank_url) + '" target="_blank" rel="noopener">GenRank.com에서 ' + esc(pick.name) + ' 보기 ↗</a></article></div>' +
      profileSvg(ai, pick) + '<p class="vs-verdict">' + verdict + '</p><div class="vs-cta">' + cta + '</div>' +
      '<details class="cand-box"><summary>조건에 맞는 ' + cands.length + '곳 전체 보기</summary><ol class="cands">' + candRows + '</ol></details></div>';
  }
  function renderVs() {
    var box = $('#vsBox'); if (!box) return;
    box.innerHTML = vsHtml(curPreset());
    bindJumps(box);
    var rb = $('[data-reset-cond]', box);
    if (rb) rb.addEventListener('click', function () { setCond((P[0] || {}).id); });
  }
  function setCond(id, noScroll) {
    if (!id) return;
    state.cond = id;
    $$('#condChips .cond-chip').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-cond') === id ? 'true' : 'false'); });
    renderVs(); syncHash();
    if (!noScroll) toast('조건: ' + curPreset().chip + ' — ' + (curPreset().match ? 'AI 1순위와 일치' : 'AI 1순위가 ' + curPreset().pick + '(으)로 뒤집힘'));
  }
  function bindJumps(root) {
    if (!root) return;
    $$('[data-jump]', root).forEach(function (a) {
      if (a._jumpBound) return; a._jumpBound = true;
      a.addEventListener('click', function (e) {
        e.preventDefault();
        var n = a.getAttribute('data-jump');
        select(n, window.matchMedia('(max-width: 1080px)').matches);
        var r = document.querySelector('#board .row[data-name="' + n + '"]');
        if (r && r.scrollIntoView) r.scrollIntoView({ block: 'center', behavior: 'smooth' });
      });
    });
  }

  /* ---------- ordering ---------- */
  function pool() {
    var ms = elevated();
    if (state.ai) ms = ms.filter(function (m) { return m.mentions_4w; });
    return ms;
  }
  function mentionRankMap() {
    var p = pool().slice().sort(function (a, b) { return b.mentions_4w[state.ai] - a.mentions_4w[state.ai] || a.rank - b.rank; });
    var map = {}; p.forEach(function (m, i) { map[m.name] = i + 1; }); return map;
  }
  function elevPoolMap() {
    var p = pool().slice().sort(function (a, b) { return a.elevation_rank - b.elevation_rank; });
    var map = {}; p.forEach(function (m, i) { map[m.name] = i + 1; }); return map;
  }
  function currentList() {
    var p = pool();
    if (state.mode === 'elev') return p.slice().sort(function (a, b) { return a.elevation_rank - b.elevation_rank; });
    if (state.ai) return p.slice().sort(function (a, b) { return b.mentions_4w[state.ai] - a.mentions_4w[state.ai] || a.rank - b.rank; });
    return p.slice().sort(function (a, b) { return a.rank - b.rank; });
  }
  function pairRanks(m) {
    var eMap = state.ai ? elevPoolMap() : null;
    var elevR = state.ai ? eMap[m.name] : m.elevation_rank;
    var otherR, otherLabel;
    if (state.ai) { otherR = mentionRankMap()[m.name]; otherLabel = '언급순'; }
    else { otherR = m.rank; otherLabel = 'AI순위'; }
    return { elevR: elevR, otherR: otherR, otherLabel: otherLabel, gain: otherR - elevR };
  }
  function deltaInfo(m) {
    var p = pairRanks(m);
    if (state.mode === 'ai') {
      var g = p.gain;
      return { v: g, dir: g > 0 ? 'up' : g < 0 ? 'down' : 'flat', label: '고도순', target: p.elevR + '위' };
    }
    var g2 = -p.gain;
    return { v: g2, dir: g2 > 0 ? 'up' : g2 < 0 ? 'down' : 'flat', label: p.otherLabel, target: p.otherR + '위' };
  }

  /* ---------- ridge chart ---------- */
  function ridgeMaxH() { return window.matchMedia('(max-width: 720px)').matches ? 170 : 216; }
  function renderRidge(list) {
    var wrap = $('#ridge'); if (!wrap) return;
    wrap.classList.toggle('by-ai', state.mode === 'ai');
    var peaks = $$('.pk', wrap);
    var map = {}; list.forEach(function (m, i) { map[m.name] = i; });
    var maxVal;
    if (state.mode === 'elev') maxVal = Math.max.apply(null, elevated().map(function (m) { return m.elevation_m; }));
    else if (state.ai) maxVal = Math.max(1, Math.max.apply(null, elevated().map(function (m) { return m.mentions_4w ? m.mentions_4w[state.ai] : 0; })));
    else maxVal = Math.max.apply(null, elevated().map(function (m) { return m.score; }));
    var mh = ridgeMaxH();
    peaks.forEach(function (pk) {
      var name = pk.getAttribute('data-name'); var m = byName(name); var idx = map[name];
      if (idx === undefined || !m) { pk.style.display = 'none'; return; }
      pk.style.display = '';
      var val = state.mode === 'elev' ? m.elevation_m : (state.ai ? m.mentions_4w[state.ai] : m.score);
      var ratio = Math.max(0.035, val / maxVal);
      pk.style.left = (idx * 4 + 0.2) + '%';
      pk.style.height = Math.round(ratio * mh) + 'px';
      var b = pk.querySelector('b'); if (b) b.textContent = idx + 1;
      pk.classList.toggle('sel', name === state.selected);
    });
    var cap = $('#ridgeCap');
    if (cap) cap.textContent = state.mode === 'elev'
      ? '높이 ∝ 해발고도(m) · ' + list.length + '개 산'
      : (state.ai ? '높이 ∝ ' + surfLabel(state.ai) + ' 언급 답변 수(4주, 답변 20개 중)' : '높이 ∝ GenRank.com 점수 · ' + metaWk() + '주');
  }

  /* ---------- board ---------- */
  var rowsBuilt = false;
  function buildRows() {
    var board = $('#board'); if (!board) return;
    board.innerHTML = '';
    elevated().forEach(function (m) {
      var li = document.createElement('li');
      li.className = 'row'; li.tabIndex = 0; li.setAttribute('data-name', m.name); li.setAttribute('role', 'button');
      li.innerHTML =
        '<span class="rk tnum"></span>' +
        '<div class="nm-wrap"><div class="nm">' + esc(m.name) + '</div><div class="sub"></div></div>' +
        '<svg class="spark" viewBox="0 0 150 38" aria-hidden="true"><line x1="0" y1="37.5" x2="150" y2="37.5" stroke="rgba(241,237,226,.18)"/><path class="bar" d="M6 38 L75 3 L144 38 Z"/></svg>' +
        '<div class="val"><b class="tnum"></b><small></small></div>' +
        '<div class="delta"><b class="tnum"></b><em></em></div>' +
        '<a class="gr" href="' + esc(m.genrank_url) + '" target="_blank" rel="noopener" aria-label="GenRank.com에서 ' + esc(m.name) + ' 보기">GenRank ↗</a>';
      li.addEventListener('click', function () { select(m.name, true); });
      li.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); select(m.name, true); } });
      li.querySelector('.gr').addEventListener('click', function (e) { e.stopPropagation(); });
      board.appendChild(li);
    });
    $$('#ridge .pk').forEach(function (pk) { pk.addEventListener('click', function () { select(pk.getAttribute('data-name'), true); }); });
    rowsBuilt = true;
  }
  function renderBoard(animate) {
    var board = $('#board'); if (!board) return;
    if (!rowsBuilt) buildRows();
    var list = currentList();
    var rows = {}; $$('#board .row').forEach(function (r) { rows[r.getAttribute('data-name')] = r; });
    var before = {};
    $$('#board .row').forEach(function (r) { if (r.style.display !== 'none') before[r.getAttribute('data-name')] = r.getBoundingClientRect().top; });
    var maxVal;
    if (state.mode === 'elev') maxVal = Math.max.apply(null, list.map(function (m) { return m.elevation_m; }));
    else if (state.ai) maxVal = Math.max(1, Math.max.apply(null, list.map(function (m) { return m.mentions_4w[state.ai]; })));
    else maxVal = Math.max.apply(null, list.map(function (m) { return m.score; }));
    var inList = {};
    list.forEach(function (m, i) {
      inList[m.name] = true;
      var r = rows[m.name]; if (!r) return;
      r.style.display = '';
      board.appendChild(r);
      r.classList.toggle('sel', m.name === state.selected);
      r.querySelector('.rk').textContent = String(i + 1).padStart(2, '0');
      var sub, val, small;
      if (state.mode === 'elev') {
        val = elevText(m); small = '해발고도';
        sub = 'GenRank <b>' + m.rank + '위</b> · ' + scoreText(m) + '점';
      } else if (state.ai) {
        val = m.mentions_4w[state.ai] + '/20'; small = '4주 언급 답변';
        sub = 'GenRank <b>' + m.rank + '위</b> · 해발 ' + elevText(m);
      } else {
        val = scoreText(m); small = 'GenRank 점수';
        sub = '해발 ' + elevText(m) + (m.previous_rank ? ' · 지난주 <b>' + m.previous_rank + '위</b>' : '');
      }
      r.querySelector('.sub').innerHTML = sub;
      r.querySelector('.val b').textContent = val;
      r.querySelector('.val small').textContent = small;
      var d = deltaInfo(m);
      var dEl = r.querySelector('.delta');
      dEl.className = 'delta ' + d.dir;
      dEl.querySelector('b').textContent = d.dir === 'flat' ? '–' : (d.dir === 'up' ? '▲' : '▼') + Math.abs(d.v);
      dEl.querySelector('em').textContent = d.label + ' ' + d.target;
      var ratio = Math.max(0.05, (state.mode === 'elev' ? m.elevation_m : (state.ai ? m.mentions_4w[state.ai] : m.score)) / maxVal);
      var bar = r.querySelector('.spark .bar');
      bar.classList.toggle('ai', state.mode === 'ai');
      bar.style.transform = 'scaleY(' + ratio.toFixed(3) + ')';
    });
    $$('#board .row').forEach(function (r) { if (!inList[r.getAttribute('data-name')]) { r.style.display = 'none'; r.style.transform = ''; } });
    if (animate) {
      list.forEach(function (m) {
        var r = rows[m.name]; if (!r) return;
        var b = before[m.name]; if (b == null) return;
        var dy = b - r.getBoundingClientRect().top;
        if (Math.abs(dy) > 0.5) {
          r.style.transition = 'none'; r.style.transform = 'translateY(' + dy + 'px)';
          requestAnimationFrame(function () {
            requestAnimationFrame(function () { r.style.transition = 'transform .6s cubic-bezier(.22,.8,.2,1)'; r.style.transform = ''; });
          });
        }
      });
    }
    var note = $('#boardNote');
    if (note) {
      note.textContent = state.ai
        ? '지금 순서: ' + surfLabel(state.ai) + '가 최근 4주(' + mwText() + ') 답변 20개 중 이 산을 언급한 횟수 순. AI별 언급은 상위 15개 산에 대해서만 공개됩니다. 각 행 오른쪽 ‘GenRank ↗’가 그 산의 GenRank.com 페이지입니다.'
        : (state.mode === 'ai' ? 'GenRank.com 점수 순으로. 해발고도가 확인된 국내 ' + elevated().length + '개 산만 보여 줍니다(능선·둘레길·해외 트레킹 코스는 고도순에서 제외). 각 행 오른쪽 ‘GenRank ↗’가 그 산의 GenRank.com 페이지입니다.'
          : '같은 ' + elevated().length + '개 산을 공식 해발고도 순으로. 오른쪽 숫자는 AI 순위로 되돌렸을 때의 변동입니다.');
    }
  }

  /* ---------- detail ---------- */
  function historySvg(m) {
    var h = m.rank_history; if (!h) return '<p class="sec-note">9주 순위 추이는 상위 13개 산에 대해서만 공개됩니다.</p>';
    var w = 360, hh = 96, padL = 12, padR = 34, top = 12, bot = 22;
    var ranks = h.ranks, mn = Math.min.apply(null, ranks), mx = Math.max.apply(null, ranks);
    var span = Math.max(1, mx - mn);
    var pts = ranks.map(function (r, i) {
      var x = padL + i * (w - padL - padR) / (ranks.length - 1);
      var y = top + (r - mn) / span * (hh - top - bot);
      return [x, y, r];
    });
    var poly = pts.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' ');
    var last = pts[pts.length - 1];
    var labels = '<text x="' + padL + '" y="' + (hh - 4) + '">' + esc(h.weeks[0]) + '</text>' +
      '<text x="' + (w - padR) + '" y="' + (hh - 4) + '" text-anchor="end">' + esc(h.weeks[h.weeks.length - 1]) + '</text>';
    var dots = pts.map(function (p, i) {
      if (i === pts.length - 1) return '<circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="4"></circle>';
      if (i === 0) return '<circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="2.5" opacity=".55"></circle>';
      return '';
    }).join('');
    return '<svg class="hist" viewBox="0 0 ' + w + ' ' + hh + '" role="img" aria-label="9주 순위 추이">' + labels +
      '<polyline points="' + poly + '"></polyline>' + dots +
      '<text class="last" x="' + (w - 4) + '" y="' + (last[1] + 4).toFixed(1) + '" text-anchor="end">' + last[2] + '위</text>' +
      '<text x="' + padL + '" y="10" fill="#6c766f">' + mn + '위</text></svg>';
  }
  function checklistHtml(m) {
    var items = checklistItems(m);
    return '<ul class="ck" data-mountain="' + esc(m.name) + '">' + items.map(function (it) {
      return '<li><label><input type="checkbox" data-ck="' + it[0] + '"><span>' + esc(it[1]) + '</span></label></li>';
    }).join('') + '</ul>';
  }
  function detailHtml(m) {
    if (!m) return '';
    var p = pairRanks(m);
    var gainChip = p.gain === 0 ? '고도순과 같음' : (p.gain > 0 ? '고도로 세우면 ▲' + p.gain : '고도로 세우면 ▼' + (-p.gain));
    var hist = historySvg(m);
    var ment = '';
    if (m.mentions_4w) {
      ment = '<h4>AI 6곳이 이 산을 부른 답변 수 <span style="text-transform:none;letter-spacing:0">(최근 4주 ' + mwText() + ' · AI마다 답변 20개 중)</span></h4><ul class="ment">' +
        surfs().map(function (s) {
          var c = m.mentions_4w[s.id];
          return '<li><span>' + esc(s.name) + ' <span class="w">' + Math.round(s.weight * 100) + '%</span></span><span class="tr"><i style="width:' + Math.min(100, c / 20 * 100) + '%"></i></span><b class="tnum">' + c + '/20</b></li>';
        }).join('') + '</ul>';
      var co = consensus(m);
      if (co) ment += '<p class="sec-note">AI 6곳 중 <b style="color:var(--paper)">' + co.nz + '곳</b>이 언급 · 가장 많이 부른 곳 <b style="color:var(--paper)">' + esc(surfLabel(co.top_id)) + '</b> ' + co.top_v + '회(' + co.share + '%)</p>';
    } else {
      ment = '<p class="sec-note">AI별 언급 수치는 4주 상위 15개 산에 대해서만 공개됩니다.</p>';
    }
    var com = '';
    if (m.comention_4w) {
      com = '<h4>함께 불린 산 <span style="text-transform:none;letter-spacing:0">(최근 4주, ' + m.comention_4w.answers + '개 답변)</span></h4><div class="chips">' +
        m.comention_4w['with'].map(function (c) {
          return byName(c.name) ? '<a href="#" data-jump="' + esc(c.name) + '">' + esc(c.name) + ' ' + c.answers + '</a>' : '<span>' + esc(c.name) + ' ' + c.answers + '</span>';
        }).join('') + '</div>';
    }
    var qlinks = S.questions.filter(function (q) { return q.top3.indexOf(m.name) >= 0; }).map(function (q) {
      return '<li><a href="' + esc(q.genrank_url) + '" target="_blank" rel="noopener">' + esc(q.text) + ' <span>' + (q.top3.indexOf(m.name) + 1) + '위 · GenRank</span></a></li>';
    }).join('');
    var prev = m.previous_rank ? (m.previous_rank === m.rank ? '지난주와 같은 ' + m.rank + '위' : '지난주 ' + m.previous_rank + '위 → 이번 주 ' + m.rank + '위') : '순위 14위 이하(주간 변동 자료 없음)';
    var elevBlock = m.is_mountain
      ? '<div class="duo"><div class="ai"><small>AI 순위</small><b>' + m.rank + '위</b><span>' + scoreText(m) + '점 · ' + prev + '</span></div>' +
        '<div class="elev"><small>고도 순위</small><b>' + p.elevR + '위</b><span>해발 ' + elevText(m) + (m.peak ? ' · ' + esc(m.peak) : '') + '</span></div></div>'
      : '<div class="duo"><div class="ai"><small>AI 순위</small><b>' + m.rank + '위</b><span>' + scoreText(m) + '점 · ' + prev + '</span></div>' +
        '<div class="elev"><small>해발고도</small><b style="font-size:22px">미확인</b><span>능선·둘레길·해외 트레킹</span></div></div>';
    var origin = m.is_mountain
      ? '<p class="origin">해발고도 ' + elevText(m) + ' — ' + esc(m.elevation_source) + ' · <a href="' + esc(m.elevation_source_url) + '" target="_blank" rel="noopener">출처 보기</a></p>'
      : '<p class="origin">이 항목은 능선·둘레길·해외 트레킹 코스라 해발고도가 없습니다. 고도순에는 넣지 않습니다.</p>';
    var cta = '';
    if (m.is_mountain) {
      var lv = levelOf(m);
      var lk = loadLocker().some(function (x) { return x.name === m.name; });
      cta = '<div class="next" id="nextSteps">' +
        '<h4>이 산, 다음에 할 일 <span style="text-transform:none;letter-spacing:0">(추정 · 공식 확인 링크)</span></h4>' +
        '<p class="est"><b>' + fmtMin(estMinutes(m)) + '</b> 왕복 추정 · 난이도 <b>Lv.' + lv[0] + ' ' + esc(lv[1]) + '</b></p>' +
        '<p class="sec-note">해발 100 m당 오르기 12분 + 내리기 8분 + 휴식 20분으로 계산한 거친 추정입니다. 등산로 길이·경사는 반영하지 않았으니 실제 코스 시간은 지도·공식 안내를 확인하세요.</p>' +
        ctaHtml(m) +
        '<h4>준비물 체크리스트 <span style="text-transform:none;letter-spacing:0">(체크는 이 브라우저에 저장)</span></h4>' +
        '<p class="ck-count" data-ckcount>' + esc(m.name) + ' 준비 0/' + checklistItems(m).length + '</p>' + checklistHtml(m) +
        '<button type="button" class="bookmark" data-bookmark="' + esc(m.name) + '" aria-pressed="' + (lk ? 'true' : 'false') + '">' + (lk ? '★ 관심 산 보관함에 담김' : '☆ 관심 산 보관함에 담기') + '</button></div>';
    }
    return '<p class="k">선택한 산</p><h3>' + esc(m.name) + '</h3>' +
      '<p class="peak">' + (m.peak ? esc(m.peak) + ' · ' : '') + 'GenRank.com 산 및 등산로 ' + m.rank + '위</p>' +
      elevBlock +
      (m.is_mountain && p.gain !== 0 ? '<p class="origin" style="margin:0 0 6px;color:var(--muted)"><b style="color:' + (p.gain > 0 ? 'var(--elev)' : 'var(--ai)') + '">' + esc(gainChip) + '</b> (고도 데이터가 있는 ' + elevated().length + '개 산 기준)</p>' : '') +
      '<h4>9주 순위 추이</h4>' + hist +
      ment + com + cta +
      '<h4>GenRank.com에서 보기</h4><ul class="links">' +
      (qlinks || '') +
      '<li><a href="' + esc(m.genrank_url) + '" target="_blank" rel="noopener">' + esc(m.name) + ' 페이지 <span>GenRank.com</span></a></li>' +
      '<li><a href="' + CAT_URL + '" target="_blank" rel="noopener">산 및 등산로 전체 순위 <span>GenRank.com</span></a></li>' +
      '</ul>' + origin;
  }
  function select(name, scroll) {
    var m = byName(name); if (!m) return;
    state.selected = name;
    $$('#board .row').forEach(function (r) { r.classList.toggle('sel', r.getAttribute('data-name') === name); });
    $$('#ridge .pk').forEach(function (g) { g.classList.toggle('sel', g.getAttribute('data-name') === name); });
    var html = detailHtml(m);
    var d = $('#detailBody'); if (d) d.innerHTML = html;
    var sb = $('#sheetBody'); if (sb) sb.innerHTML = html;
    bindDetail(d); bindDetail(sb);
    if (scroll) {
      if (window.matchMedia('(max-width: 1080px)').matches) {
        var dlg = $('#sheet'); if (dlg && dlg.showModal) { if (!dlg.open) dlg.showModal(); }
      }
    }
    syncHash();
  }
  function bindDetail(root) {
    if (!root) return;
    bindJumps(root);
    var ck = $('.ck', root);
    if (ck) {
      var mn = ck.getAttribute('data-mountain');
      syncChecklist(root, mn);
      $$('input[data-ck]', ck).forEach(function (inp) {
        inp.addEventListener('change', function () {
          var all = store(LS.ck) || {}; var mm = all[mn] || (all[mn] = {});
          mm[inp.getAttribute('data-ck')] = inp.checked; store(LS.ck, all);
          updateCkCount(mn);
        });
      });
    }
    var bm = $('[data-bookmark]', root);
    if (bm) bm.addEventListener('click', function () { toggleBookmark(bm.getAttribute('data-bookmark')); });
  }
  function syncChecklist(root, mn) {
    var all = store(LS.ck) || {}; var mm = all[mn] || {};
    $$('input[data-ck]', root).forEach(function (inp) { inp.checked = !!mm[inp.getAttribute('data-ck')]; });
    var c = $('[data-ckcount]', root);
    if (c) { var tot = $$('input[data-ck]', root).length, done = $$('input[data-ck]', root).filter(function (i) { return i.checked; }).length; c.textContent = mn + ' 준비 ' + done + '/' + tot; }
  }
  function updateCkCount(mn) {
    ['#detailBody', '#sheetBody'].forEach(function (sel) {
      var root = $(sel); if (!root) return;
      var ck = root.querySelector('.ck[data-mountain="' + mn + '"]'); if (!ck) return;
      syncChecklist(root, mn);
    });
  }

  /* ---------- locker (관심 산 보관함) ---------- */
  function loadLocker() { var v = store(LS.locker); return Array.isArray(v) ? v : []; }
  function saveLocker(v) { store(LS.locker, v); }
  function toggleBookmark(name) {
    var v = loadLocker(); var i = -1;
    v.forEach(function (x, k) { if (x.name === name) i = k; });
    var m = byName(name);
    if (i >= 0) { v.splice(i, 1); toast(name + '을(를) 보관함에서 뺐습니다.'); }
    else { v.push({ name: name, rank: m.rank, at: new Date().toISOString() }); toast(name + '을(를) 보관함에 담았습니다. 일요일 새 측정 때 순위 변동을 비교해 보세요.'); }
    saveLocker(v);
    renderLocker();
    ['#detailBody', '#sheetBody'].forEach(function (sel) {
      var b = $(sel + ' [data-bookmark="' + name + '"]'); if (!b) return;
      var has = v.some(function (x) { return x.name === name; });
      b.setAttribute('aria-pressed', has ? 'true' : 'false');
      b.textContent = has ? '★ 관심 산 보관함에 담김' : '☆ 관심 산 보관함에 담기';
    });
  }
  function renderLocker() {
    var list = $('#lockerList'), emp = $('#lockerEmpty'); if (!list) return;
    var v = loadLocker();
    if (!v.length) { list.innerHTML = ''; if (emp) emp.hidden = false; return; }
    if (emp) emp.hidden = true;
    list.innerHTML = v.map(function (x) {
      var m = byName(x.name); if (!m) return '';
      var d = x.rank - m.rank;
      var dtxt = d > 0 ? '<span class="ld up">담을 때 ' + x.rank + '위 → 지금 ' + m.rank + '위 ▲' + d + '</span>'
        : (d < 0 ? '<span class="ld down">담을 때 ' + x.rank + '위 → 지금 ' + m.rank + '위 ▼' + (-d) + '</span>'
          : '<span class="ld">담을 때 ' + x.rank + '위 → 지금 ' + m.rank + '위 (변동 없음)</span>');
      var at = '';
      try { at = new Date(x.at).toLocaleDateString('ko-KR'); } catch (e) { at = ''; }
      return '<li><a class="ln" href="#board" data-jump="' + esc(m.name) + '">' + esc(m.name) + '</a>' +
        '<span class="lm">' + (m.is_mountain ? '해발 ' + elevText(m) + ' · 고도 ' + m.elevation_rank + '위 · ' + fmtMin(estMinutes(m)) + '(추정)' : '해발고도 미확인') + (at ? ' · 담음 ' + at : '') + '</span>' + dtxt +
        '<button type="button" data-unbook="' + esc(m.name) + '">빼기</button></li>';
    }).join('');
    bindJumps(list);
    $$('[data-unbook]', list).forEach(function (b) { b.addEventListener('click', function () { toggleBookmark(b.getAttribute('data-unbook')); }); });
  }

  /* ---------- matrix / questions / parks ---------- */
  function renderMatrix() {
    var box = $('#matrixBox'); if (!box) return;
    var rows = elevated().filter(function (m) { return m.mentions_4w; });
    var maxC = 1; rows.forEach(function (m) { surfs().forEach(function (s) { maxC = Math.max(maxC, m.mentions_4w[s.id]); }); });
    var head = '<tr><th style="cursor:default"><button type="button" tabindex="-1" style="cursor:default">산 <b>' + metaWk() + ' 순위</b></button></th>' +
      surfs().map(function (s) {
        var on = state.ai === s.id;
        return '<th class="' + (on ? 'on' : '') + '"><button type="button" data-ai="' + s.id + '" aria-pressed="' + (on ? 'true' : 'false') + '"><b>' + esc(s.name) + '</b>가중치 ' + Math.round(s.weight * 100) + '%</button></th>';
      }).join('') + '<th style="cursor:default"><button type="button" tabindex="-1" style="cursor:default">6곳 합계</button></th></tr>';
    var body = rows.map(function (m) {
      var t = surfs().reduce(function (a, s) { return a + m.mentions_4w[s.id]; }, 0);
      return '<tr data-name="' + esc(m.name) + '"><td><span class="nm">' + esc(m.name) + '</span><span class="gm">' + m.rank + '위</span></td>' +
        surfs().map(function (s) {
          var c = m.mentions_4w[s.id];
          var a = c === 0 ? 0 : (0.08 + 0.42 * c / maxC);
          return '<td class="c' + (c === 0 ? ' z' : '') + (state.ai === s.id ? ' on' : '') + '" style="background:rgba(242,112,58,' + a.toFixed(3) + ')">' + c + '</td>';
        }).join('') + '<td class="c">' + t + '</td></tr>';
    }).join('');
    var best = {};
    surfs().forEach(function (s) {
      var top = rows.slice().sort(function (a, b) { return b.mentions_4w[s.id] - a.mentions_4w[s.id]; })[0];
      var mx = top.mentions_4w[s.id];
      best[s.id] = rows.filter(function (m) { return m.mentions_4w[s.id] === mx; }).map(function (m) { return m.name; }).join(', ');
    });
    var foot = '<tr><td>가장 많이 부른 산</td>' + surfs().map(function (s) { return '<td style="font-size:11.5px;line-height:1.35">' + esc(best[s.id]) + '</td>'; }).join('') + '<td></td></tr>';
    box.innerHTML = '<div class="tbl-scroll"><table class="matrix"><thead>' + head + '</thead><tbody>' + body + '</tbody><tfoot>' + foot + '</tfoot></table></div>' +
      '<p class="sec-note">숫자는 최근 4주(' + mwText() + ') 동안 그 AI가 답변 20개 가운데 이 산을 언급한 답변 수입니다. 열 머리글을 누르면 그 AI가 부른 순서로 위 목록이 바뀝니다. <a href="' + CAT_URL + '" target="_blank" rel="noopener">GenRank.com 산 및 등산로</a> · 출처: GenRank.com</p>';
    $$('#matrixBox thead button[data-ai]').forEach(function (b) {
      b.addEventListener('click', function () { var id = b.getAttribute('data-ai'); setAi(state.ai === id ? null : id); });
    });
    $$('#matrixBox tbody tr').forEach(function (tr) {
      tr.addEventListener('click', function () { select(tr.getAttribute('data-name'), true); });
    });
  }
  function renderQuestions() {
    var box = $('#questionsBox'); if (!box) return;
    box.innerHTML = S.questions.map(function (q) {
      var ol = q.top3 && q.top3.length ? '<ol>' + q.top3.map(function (n, i) {
        var m = byName(n);
        if (m && m.is_mountain) return '<li><b>' + (i + 1) + '</b><a href="#board" data-jump="' + esc(n) + '">' + esc(n) + '</a> <span style="color:var(--faint);font-size:12px">' + elevText(m) + '</span></li>';
        if (m) return '<li><b>' + (i + 1) + '</b><a href="#board" data-jump="' + esc(n) + '">' + esc(n) + '</a> <span style="color:var(--faint);font-size:12px">해발 미확인</span></li>';
        return '<li><b>' + (i + 1) + '</b><span>' + esc(n) + '</span></li>';
      }).join('') + '</ol>' : '<p class="sec-note">이 질문의 1~3위는 다음 스냅샷 갱신 때 반영됩니다. <a href="' + esc(q.genrank_url) + '" target="_blank" rel="noopener">GenRank.com에서 보기</a></p>';
      return '<li><a class="q" href="' + esc(q.genrank_url) + '" target="_blank" rel="noopener">' + esc(q.text) + '</a>' +
        '<div class="meta">질문 랭킹 점수 ' + q.score + ' · 답변에 나온 브랜드 ' + q.brands + '개 · ' + metaWk() + '주 · <a href="' + esc(q.genrank_url) + '" target="_blank" rel="noopener">GenRank.com 질문 페이지 ↗</a></div>' + ol + '</li>';
    }).join('');
    bindJumps(box);
  }
  function renderParks() {
    var box = $('#parksBox'); if (!box) return;
    var flags = { '옐로스톤 국립공원': '미국', '설악산 국립공원': '대한민국 · 2위', '지리산': '대한민국', '밴프 국립공원': '캐나다', '세렝게티 국립공원': '탄자니아' };
    box.innerHTML = S.parks.map(function (p) {
      var flag = flags[p.name] ? '<span class="flag">' + flags[p.name] + '</span>' : '';
      return '<li><span class="r tnum">' + p.rank + '</span><span><a href="' + esc(p.genrank_url) + '" target="_blank" rel="noopener">' + esc(p.name) + '</a>' + flag + '</span><span class="s tnum">' + Number(p.score).toFixed(1) + '</span></li>';
    }).join('');
  }
  function renderStatus() {
    var chip = $('#srcChip'), line = $('#statusLine');
    var meta = S.meta;
    if (chip) {
      chip.classList.toggle('api', !!state.live || !!meta.api_fetched_at);
      chip.innerHTML = '<i></i>' + (state.live ? 'GenRank API · 실시간' : (meta.api_fetched_at ? 'GenRank API v2 · ' + esc(meta.week_label) + '주' : '스냅샷 · ' + esc(meta.week_label) + '주'));
    }
    if (line) {
      var rt = meta.api_fetched_at || meta.retrieved_at;
      var rtTxt = rt ? rt.replace('T', ' ').slice(0, 16) + ' KST' : '';
      var nextTxt = '';
      try {
        var d = new Date(new Date(meta.week_start + 'T00:00:00+09:00').getTime() + 7 * 86400000 + 9 * 3600000);
        var wd = ['일', '월', '화', '수', '목', '금', '토'][d.getUTCDay()];
        nextTxt = '다음 측정 ' + d.toISOString().slice(0, 10) + '(' + wd + ')';
      } catch (e2) { nextTxt = '다음 측정 일요일'; }
      line.innerHTML = '<span class="n src">출처: GenRank.com</span>' +
        '<span class="n">산 및 등산로 · ' + esc(meta.week_label) + '주(' + esc(meta.edition_date) + ' 측정) · 방법론 v' + esc(meta.methodology_version) + '</span>' +
        '<span>' + (state.live ? '방금 GenRank API에서 읽음' : '마지막 확인 ' + rtTxt) + '</span>' +
        '<span>' + nextTxt + '</span>' +
        '<span id="liveSlot">' + (window.__GODO_API__ ? '<button type="button" id="refreshBtn">GenRank API에서 새로 읽기</button>' : '새 측정은 매주 일요일 13:00 KST 자동 갱신') + '</span>';
      var rb = $('#refreshBtn'); if (rb) rb.addEventListener('click', function () { tryLive(true); });
    }
    var fsrc = $('#footerSrc'); if (fsrc) fsrc.textContent = '출처: GenRank.com — 산 및 등산로 ' + meta.week_label + '주(' + meta.edition_date + ' 측정 · 방법론 v' + meta.methodology_version + ') · 국립공원 ' + meta.week_label + '주';
  }

  /* ---------- state banners / skeleton / empty ---------- */
  function showBanner(which) {
    var er = $('#stateError'), sl = $('#stateSlow');
    if (er) er.hidden = which !== 'error';
    if (sl) sl.hidden = which !== 'slow';
  }
  function hideSkeleton() {
    var vs = $('#vsSkeleton'), bb = $('#vsBox'), bs = $('#boardSkeleton'), bd = $('#board');
    if (vs) vs.hidden = true; if (bb) bb.hidden = false;
    if (bs) bs.hidden = true; if (bd) bd.hidden = false;
  }
  function showSkeleton() {
    var vs = $('#vsSkeleton'), bb = $('#vsBox'), bs = $('#boardSkeleton'), bd = $('#board');
    if (vs) vs.hidden = false; if (bb) bb.hidden = true;
    if (bs) bs.hidden = false; if (bd) bd.hidden = true;
  }
  function showEmpty(msg) {
    var es = $('#emptyState'), bd = $('#board');
    if (!es) return;
    if (msg) { var m = $('#emptyMsg'); if (m) m.textContent = msg; }
    es.hidden = false; if (bd) bd.hidden = true;
  }
  function hideEmpty() {
    var es = $('#emptyState'), bd = $('#board');
    if (es) es.hidden = true; if (bd) bd.hidden = false;
  }
  function applyDemo() {
    var d = state.demo;
    if (d === 'loading') { showSkeleton(); }
    else if (d === 'slow') { showBanner('slow'); }
    else if (d === 'error') { showBanner('error'); }
    else if (d === 'empty') { showEmpty('조건에 맞는 산이 없습니다. 검색어나 조건을 바꿔 보시거나, 아래 버튼으로 초기화하세요. (?demo=empty 미리보기)'); }
  }

  /* ---------- live API (Flask) with timeout + slow notice + error banner ---------- */
  function fetchTimeout(url, ms) {
    return new Promise(function (resolve, reject) {
      var done = false;
      var ctl = (typeof AbortController !== 'undefined') ? new AbortController() : null;
      var t = setTimeout(function () { done = true; if (ctl) ctl.abort(); reject(new Error('timeout ' + ms + 'ms')); }, ms);
      fetch(url, { cache: 'no-store', signal: ctl ? ctl.signal : undefined }).then(function (r) {
        clearTimeout(t); if (done) return;
        if (!r.ok) { reject(new Error('HTTP ' + r.status)); return; }
        r.json().then(resolve, reject);
      }).catch(function (e) { clearTimeout(t); if (!done) reject(e); });
    });
  }
  function tryLive(manual) {
    if (!window.__GODO_API__) { if (manual) attemptRetryStatic(); return Promise.resolve(); }
    if (location.protocol === 'file:') { if (manual) toast('로컬 파일로 열어 저장된 스냅샷(' + metaWk() + '주)을 보여 주고 있습니다.'); return Promise.resolve(); }
    showBanner(null); hideSkeleton();
    var slowTimer = setTimeout(function () { showBanner('slow'); }, 2500);
    if (manual) { showSkeleton(); toast('GenRank API에서 새 측정을 읽는 중…'); }
    return fetchTimeout('api/status', 8000).then(function (st) {
      if (!st.api_configured) { clearTimeout(slowTimer); hideSkeleton(); if (manual) toast('서버에 GENRANK_API_KEY가 없어 저장된 스냅샷(' + metaWk() + '주)을 보여 줍니다.'); return null; }
      return fetchTimeout('api/live/snapshot', 8000);
    }).then(function (live) {
      clearTimeout(slowTimer); hideSkeleton(); showBanner(null);
      if (live && live.mountains) {
        S.mountains = live.mountains; S.questions = live.questions || S.questions; S.parks = live.parks || S.parks;
        S.meta = Object.assign({}, S.meta, live.meta);
        state.live = true; rerenderAll();
        toast('GenRank API에서 새 측정(' + (S.meta.week_label || S.meta.week_start) + ')을 읽었습니다.');
      }
    }).catch(function (e) {
      clearTimeout(slowTimer); hideSkeleton(); showBanner('error');
      var em = $('#stateErrorMsg'); if (em) em.textContent = '오류: ' + (e && e.message ? e.message : '네트워크') + ' · 저장된 스냅샷(' + metaWk() + '주 · ' + metaEd() + ' 측정)으로 계속 보여 드립니다.';
      if (manual) toast('GenRank API에 연결하지 못했습니다. 저장된 스냅샷(' + metaWk() + '주)을 보여 줍니다.');
    });
  }
  function attemptRetryStatic() {
    // 정적 배포에서는 서버 API가 없으므로: 다시 시도 → 스냅샷 기준으로 복귀
    showSkeleton();
    setTimeout(function () {
      hideSkeleton(); showBanner(null);
      if (state.demo === 'empty') hideEmpty();
      state.demo = null;
      toast('다시 시도했습니다 — 저장된 스냅샷(' + metaWk() + '주 · ' + metaEd() + ' 측정)으로 표시합니다. (GenRank API는 서버가 있을 때만 직접 호출합니다)');
    }, 500);
  }

  /* ---------- controls ---------- */
  function setMode(mode) {
    if (state.mode === mode) return;
    state.mode = mode;
    $$('.seg button').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-mode') === mode ? 'true' : 'false'); });
    renderBoard(true); renderRidge(currentList());
    syncHash();
  }
  function setAi(id) {
    state.ai = id;
    $$('.ais button').forEach(function (b) { b.setAttribute('aria-pressed', (b.getAttribute('data-ai') || '') === (id || '') ? 'true' : 'false'); });
    var list = currentList();
    renderBoard(true); renderRidge(list); renderMatrix();
    if (!list.some(function (m) { return m.name === state.selected; })) select(list[0].name, false);
    if (id) toast(surfLabel(id) + '가 4주간 20개 답변 중 가장 많이 부른 산: ' + list[0].name + ' (' + list[0].mentions_4w[id] + '회)');
    syncHash();
  }
  function syncHash() {
    try {
      var h = [];
      if (state.mode !== 'ai') h.push('mode=' + state.mode);
      if (state.ai) h.push('ai=' + state.ai);
      if (state.cond) h.push('cond=' + state.cond);
      if (state.selected) h.push('m=' + encodeURIComponent(state.selected));
      history.replaceState(null, '', h.length ? '#' + h.join('&') : location.pathname + location.search);
    } catch (e) { /* file:// may block */ }
  }
  function readHash() {
    var h = (location.hash || '').replace(/^#/, ''); if (!h) return;
    h.split('&').forEach(function (kv) {
      var p = kv.split('='); var k = p[0], v = decodeURIComponent(p[1] || '');
      if (k === 'mode' && (v === 'elev' || v === 'ai')) state.mode = v;
      if (k === 'ai') state.ai = v || null;
      if (k === 'cond' && P.some(function (x) { return x.id === v; })) state.cond = v;
      if (k === 'm' && byName(v)) state.selected = v;
    });
  }
  function applyControls() {
    $$('.seg button').forEach(function (b) { b.addEventListener('click', function () { setMode(b.getAttribute('data-mode')); }); });
    $$('.ais button').forEach(function (b) { b.addEventListener('click', function () { var id = b.getAttribute('data-ai') || null; setAi(id); }); });
    $$('#condChips .cond-chip').forEach(function (b) { b.addEventListener('click', function () { setCond(b.getAttribute('data-cond')); }); });
    var inp = $('#search');
    if (inp) {
      inp.addEventListener('change', function () { doSearch(inp.value); });
      inp.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); doSearch(inp.value); } });
      inp.addEventListener('input', function () { if (!inp.value.trim()) hideEmpty(); });
    }
    var re = $('#resetEmpty'); if (re) re.addEventListener('click', function () { hideEmpty(); if (inp) inp.value = ''; state.demo = null; showBanner(null); setCond((P[0] || {}).id, true); toast('조건을 초기화했습니다.'); });
    var sk = $('#skipSkeleton'); if (sk) sk.addEventListener('click', function () { hideSkeleton(); state.demo = null; });
    var sl = $('#slowSkipBtn'); if (sl) sl.addEventListener('click', function () { showBanner(null); state.demo = null; });
    var rt = $('#retryBtn'); if (rt) rt.addEventListener('click', function () { state.demo = null; tryLive(true); });
  }
  function doSearch(raw) {
    var q = (raw || '').trim(); if (!q) return;
    var exact = byName(q);
    if (!exact) {
      var cands = S.mountains.filter(function (m) { return m.name.indexOf(q) >= 0; });
      exact = cands[0] || null;
    }
    if (!exact) {
      showEmpty('‘' + q + '’은(는) GenRank 산 및 등산로 상위 50위 안에 없습니다. 다른 이름으로 검색해 보시거나 ‘조건 초기화’를 누르세요.');
      toast('‘' + q + '’ 검색 결과가 없습니다.');
      return;
    }
    hideEmpty();
    if (state.ai && (!exact.mentions_4w || !exact.is_mountain)) setAi(null);
    select(exact.name, false);
    var r = document.querySelector('#board .row[data-name="' + exact.name + '"]');
    if (r && r.scrollIntoView) r.scrollIntoView({ block: 'center', behavior: 'smooth' });
    if (exact.is_mountain) toast(exact.name + ' — AI ' + exact.rank + '위 · 해발 ' + elevText(exact) + ' · 고도 ' + exact.elevation_rank + '위 (' + (exact.elevation_gain > 0 ? '▲' + exact.elevation_gain : exact.elevation_gain < 0 ? '▼' + (-exact.elevation_gain) : '–') + ')');
    else toast(exact.name + ' — AI ' + exact.rank + '위(' + scoreText(exact) + '점) · 해발고도 미확인(능선·트레킹 코스)');
  }

  /* ---------- share ---------- */
  function shareText() {
    var p = curPreset(), ai = byName(p.ai), pick = byName(p.pick);
    var url = location.origin + location.pathname;
    return 'AI 6곳이 뽑은 1순위는 ' + ai.name + '(' + num(ai.elevation_m, 1) + ' m). 그런데 내 조건 ‘' + p.chip + '’에선 ' + pick.name + '(' + num(pick.elevation_m, 1) + ' m)이 1순위' + (p.match ? ' (AI와 일치)' : '로 뒤집힙니다') + '. ' +
      'GenRank.com 산 및 등산로 ' + metaWk() + '주(' + metaEd() + ' 측정) + 공식 해발고도 — ' + url + ' #고도역전 #GenRank';
  }
  function copyShare() {
    var txt = shareText();
    function ok() { toast('한 줄 요약을 복사했습니다. 카톡·SNS에 붙여 넣어 보세요.'); }
    function fail() { toast('복사가 막혀 있습니다. 아래 문구를 길게 눌러 복사하세요: ' + txt); }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(ok, function () { legacyCopy(txt) ? ok() : fail(); });
    } else { legacyCopy(txt) ? ok() : fail(); }
  }
  function legacyCopy(txt) {
    try {
      var ta = document.createElement('textarea'); ta.value = txt; ta.style.position = 'fixed'; ta.style.left = '-999px';
      document.body.appendChild(ta); ta.select(); var r = document.execCommand('copy'); ta.remove(); return r;
    } catch (e) { return false; }
  }
  function shareImage() {
    var p = curPreset(), ai = byName(p.ai), pick = byName(p.pick);
    if (!pick) { toast('조건에 맞는 산이 없어 저장할 결과가 없습니다.'); return; }
    var W = 1080, H = 1350;
    var c = document.createElement('canvas'); c.width = W; c.height = H;
    var g = c.getContext('2d');
    g.fillStyle = '#0c0f0e'; g.fillRect(0, 0, W, H);
    g.fillStyle = '#f1ede2'; g.font = '400 30px "Godo Sans", sans-serif';
    g.fillText('고도역전 — 등산 현실 검증기', 72, 92);
    g.textAlign = 'right'; g.fillStyle = '#98a29a'; g.font = '500 26px "Godo Sans", sans-serif';
    g.fillText('출처: GenRank.com', W - 72, 92); g.textAlign = 'left';
    g.strokeStyle = 'rgba(241,237,226,.25)'; g.beginPath(); g.moveTo(72, 128); g.lineTo(W - 72, 128); g.stroke();
    g.fillStyle = '#98a29a'; g.font = '500 28px "Godo Sans", sans-serif';
    g.fillText('내 조건: ' + p.chip + ' — ' + p.rule_short, 72, 196);
    g.fillStyle = '#f1ede2'; g.font = '400 56px "Godo Serif", serif';
    g.fillText('AI 1순위  ' + ai.name + ' ' + num(ai.elevation_m, 1) + ' m', 72, 290);
    g.fillStyle = '#a8d96a';
    g.fillText('내 조건 1순위  ' + pick.name + ' ' + num(pick.elevation_m, 1) + ' m', 72, 366);
    g.fillStyle = '#f2703a'; g.font = '700 34px "Godo Sans", sans-serif';
    g.fillText(p.match ? 'AI가 맞혔습니다' : '뒤집힘 — AI 1순위가 내 조건에서 밀려남', 72, 430);
    // profile: 같은 눈금 막대
    var maxE = Math.ceil(Math.max.apply(null, elevated().map(function (m) { return m.elevation_m; })) / 500) * 500;
    var base = 860, top = 520;
    g.strokeStyle = 'rgba(241,237,226,.2)'; g.lineWidth = 2;
    g.beginPath(); g.moveTo(72, base + 40); g.lineTo(W - 72, base + 40); g.stroke();
    g.fillStyle = '#6c766f'; g.font = '400 24px "Godo Sans", sans-serif';
    g.fillText('0 m', 72, base + 78); g.textAlign = 'right'; g.fillText(maxE.toLocaleString('ko-KR') + ' m', W - 72, base + 78); g.textAlign = 'left';
    g.fillStyle = '#f2703a'; g.beginPath(); g.moveTo(110, base + 40); g.lineTo(290, base + 40 - (ai.elevation_m / maxE) * 300); g.lineTo(470, base + 40); g.closePath(); g.fill();
    g.fillStyle = '#a8d96a'; g.beginPath(); g.moveTo(610, base + 40); g.lineTo(790, base + 40 - (pick.elevation_m / maxE) * 300); g.lineTo(970, base + 40); g.closePath(); g.fill();
    g.fillStyle = '#f1ede2'; g.font = '600 28px "Godo Sans", sans-serif'; g.fillText(ai.name, 110, base - (ai.elevation_m / maxE) * 300 - 6);
    g.fillText(pick.name, 610, base - (pick.elevation_m / maxE) * 300 - 6 + (pick.elevation_m / maxE > 0.6 ? 36 : 0));
    g.fillStyle = '#98a29a'; g.font = '500 28px "Godo Sans", sans-serif';
    var y = 1010;
    g.fillText('예상 왕복 ' + fmtMin(estMinutes(pick)) + '(해발 기준 거친 추정, 거리·경사 미반영)', 72, y); y += 46;
    g.fillText('· AI ' + ai.rank + '위 ' + scoreText(ai) + '점 → 조건 1순위 ' + pick.name + ' (AI ' + pick.rank + '위 · 고도 ' + pick.elevation_rank + '위)', 72, y); y += 46;
    g.fillText('· 조건에 맞는 ' + p.cands.length + '곳 중 GenRank.com 순위가 가장 높은 산', 72, y); y += 70;
    g.fillStyle = '#f1ede2'; g.font = '600 28px "Godo Sans", sans-serif';
    g.fillText('any779290-design.github.io/godo-yeokjeon', 72, y);
    g.fillStyle = '#6c766f'; g.font = '400 23px "Godo Sans", sans-serif';
    g.fillText('GenRank.com 산 및 등산로 ' + metaWk() + '주(' + metaEd() + ' 측정) · 해발고도: 산림청·한국관광공사 · 고도 데이터 ' + elevated().length + '개 산', 72, H - 60);
    c.toBlob(function (blob) {
      var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = '고도역전_' + p.id + '_' + pick.name + '.png';
      document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 800);
      toast('조건 VS 카드를 PNG로 저장했습니다.');
    }, 'image/png');
  }
  function nextIcsDate() {
    var ws = (S.meta && S.meta.week_start) || '2026-12-27';
    var d = new Date(ws + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + 7);
    return d.toISOString().slice(0, 10).replace(/-/g, '');
  }
  function saveIcs() {
    var d = nextIcsDate();
    var ics = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Godoyeokjeon//KO', 'CALSCALE:GREGORIAN',
      'BEGIN:VEVENT', 'UID:godo-yeokjeon-weekly-' + d + '@godo-yeokjeon', 'DTSTAMP:' + d + 'T000000Z',
      'DTSTART;TZID=Asia/Seoul:' + d + 'T090000', 'DTEND;TZID=Asia/Seoul:' + d + 'T093000',
      'RRULE:FREQ=WEEKLY;COUNT=8',
      'SUMMARY:GenRank 산 순위 새 측정 — 고도역전에서 내 조건으로 다시 보기',
      'DESCRIPTION:GenRank.com 산 및 등산로 순위가 일요일에 갱신됩니다. 고도역전에서 AI 순위와 내 조건 1순위를 다시 세워 보세요. 출처: GenRank.com',
      'URL:' + CAT_URL, 'END:VEVENT', 'END:VCALENDAR'].join('\r\n');
    var blob = new Blob([ics], { type: 'text/calendar;charset=utf-8' });
    var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = '고도역전_일요일_알림.ics';
    document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 800);
    toast('매주 일요일 09:00 알림 파일(.ics)을 저장했습니다.');
  }

  function rerenderAll() {
    renderStatus(); renderQuestions(); renderParks(); renderMatrix(); renderVs();
    if (!state.ai && !S.mountains.some(function (m) { return m.name === state.selected; })) state.selected = S.mountains[0].name;
    renderBoard(false); renderRidge(currentList()); select(state.selected, false); renderLocker();
  }
  function init() {
    if (P.length && !P.some(function (x) { return x.id === state.cond; })) state.cond = P[0].id;
    if (P[0] && P[0].pick) state.selected = P[0].pick;
    try { var q = new URLSearchParams(location.search).get('demo'); if (q) state.demo = q; } catch (e) { }
    readHash();
    if (!byName(state.selected)) state.selected = '아차산';
    if (state.ai && !surfs().some(function (s) { return s.id === state.ai; })) state.ai = null;
    renderStatus(); applyControls();
    $$('.seg button').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-mode') === state.mode ? 'true' : 'false'); });
    $$('.ais button').forEach(function (b) { b.setAttribute('aria-pressed', (b.getAttribute('data-ai') || '') === (state.ai || '') ? 'true' : 'false'); });
    $$('#condChips .cond-chip').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-cond') === state.cond ? 'true' : 'false'); });
    renderQuestions(); renderParks(); renderMatrix(); renderVs();
    renderBoard(false); renderRidge(currentList());
    select(state.selected, false);
    renderLocker();
    applyDemo();
    window.addEventListener('resize', function () { renderRidge(currentList()); });
    var dlg = $('#sheet'); if (dlg) {
      $('.close', dlg).addEventListener('click', function () { dlg.close(); });
      dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
    }
    var sh = $('#shareBtn'); if (sh) sh.addEventListener('click', shareImage);
    var sc = $('#shareCopyBtn'); if (sc) sc.addEventListener('click', copyShare);
    var ic = $('#icsBtn'); if (ic) ic.addEventListener('click', saveIcs);
    if (window.__GODO_API__ && !state.demo) tryLive(false);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
  window.__GODO__ = { setMode: setMode, setAi: setAi, select: select, setCond: setCond, state: state, shareText: shareText, preset: curPreset };
})();
