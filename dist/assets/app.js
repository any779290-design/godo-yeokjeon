/* 고도역전 프런트엔드 — 데이터: window.__GR_SNAPSHOT__ (GenRank.com 2026-52주) */
(function () {
  'use strict';
  var S = window.__GR_SNAPSHOT__;
  if (!S) return;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var state = { mode: 'ai', ai: null, selected: '아차산', live: false };
  var CAT_URL = 'https://www.genrank.com/ko-kr/c/places-travel-mountains';
  var PARKS_URL = 'https://www.genrank.com/ko-kr/c/places-travel-parks';
  var entityBase = 'https://www.genrank.com/ko-kr/e/';

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]; }); }
  function num(v, d) { return Number(v).toLocaleString('ko-KR', { minimumFractionDigits: d || 0, maximumFractionDigits: d == null ? 1 : d }); }
  function elevText(m) { return num(m.elevation_m, 1).replace(/\.0$/, '') + ' m'; }
  function scoreText(m) { return Number(m.score).toFixed(1); }
  function mountains() { return S.mountains; }
  function elevated() { return S.mountains.filter(function (m) { return m.is_mountain; }); }
  function byName(n) { return S.mountains.filter(function (m) { return m.name === n; })[0] || null; }
  function surfs() { return S.meta.surfaces; }
  function toast(msg) {
    var t = $('#toast'); if (!t) { t = document.createElement('div'); t.id = 'toast'; document.body.appendChild(t); }
    t.textContent = msg; t.classList.add('show');
    clearTimeout(toast._t); toast._t = setTimeout(function () { t.classList.remove('show'); }, 2600);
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
  // gain = other-rank-number - elevation-rank-number (positive = rises when sorted by height)
  function pairRanks(m) {
    var eMap = state.ai ? elevPoolMap() : null;
    var elevR = state.ai ? eMap[m.name] : m.elevation_rank;
    var otherR, otherLabel;
    if (state.ai) { otherR = mentionRankMap()[m.name]; otherLabel = '언급순'; }
    else { otherR = m.rank; otherLabel = 'AI순위'; }
    return { elevR: elevR, otherR: otherR, otherLabel: otherLabel, gain: otherR - elevR };
  }
  function deltaInfo(m, idx) {
    var p = pairRanks(m);
    if (state.mode === 'ai') {
      var g = p.gain;
      return { v: g, dir: g > 0 ? 'up' : g < 0 ? 'down' : 'flat', label: '고도순', target: p.elevR + '위' };
    }
    var g2 = -p.gain;
    return { v: g2, dir: g2 > 0 ? 'up' : g2 < 0 ? 'down' : 'flat', label: p.otherLabel, target: p.otherR + '위' };
  }
  function deltaHtml(d) {
    var arrow = d.dir === 'up' ? '▲' : d.dir === 'down' ? '▼' : '–';
    var txt = d.dir === 'flat' ? '변동 없음' : arrow + Math.abs(d.v);
    return '<b class="tnum">' + txt + '</b><em>' + d.label + ' ' + d.target + '</em>';
  }

  /* ---------- ridge chart ---------- */
  var RIDGE = { maxH: Math.round(216) };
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
  function surfLabel(id) { var s = surfs().filter(function (x) { return x.id === id; })[0]; return s ? s.name : id; }
  function metaWk() { return (S.meta && S.meta.week_label) || '2026-52'; }
  function metaEd() { return (S.meta && S.meta.edition_date) || '2026-12-20'; }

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
        '<div class="delta"><b class="tnum"></b><em></em></div>';
      li.addEventListener('click', function () { select(m.name, true); });
      li.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); select(m.name, true); } });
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
      var d = deltaInfo(m, i);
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
        ? '지금 순서: ' + surfLabel(state.ai) + '가 최근 4주(2026-49~52) 답변 20개 중 이 산을 언급한 횟수 순. AI별 언급은 상위 15개 산에 대해서만 공개됩니다.'
        : (state.mode === 'ai' ? '25개 산을 GenRank.com 점수 순으로. 해발고도가 확인된 국내 25개 산만 보여 줍니다(능선·둘레길·해외 트레킹 25개는 제외).'
          : '같은 25개 산을 공식 해발고도 순으로. 오른쪽 위 숫자는 AI 순위로 되돌렸을 때의 변동입니다.');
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
      '<text x="' + padL + '" y="10" fill="#6c766f">' + (mn === 1 ? '1위' : mn + '위') + '</text></svg>';
  }
  function detailHtml(m) {
    if (!m) return '';
    var p = pairRanks(m);
    var gainChip = p.gain === 0 ? '고도순과 같음' : (p.gain > 0 ? '고도로 세우면 ▲' + p.gain : '고도로 세우면 ▼' + (-p.gain));
    var hist = historySvg(m);
    var ment = '';
    if (m.mentions_4w) {
      ment = '<h4>AI 6곳이 이 산을 부른 답변 수 <span style="text-transform:none;letter-spacing:0">(최근 4주 · AI마다 답변 20개 중)</span></h4><ul class="ment">' +
        surfs().map(function (s) {
          var c = m.mentions_4w[s.id];
          return '<li><span>' + esc(s.name) + ' <span class="w">' + Math.round(s.weight * 100) + '%</span></span><span class="tr"><i style="width:' + Math.min(100, c / 20 * 100) + '%"></i></span><b class="tnum">' + c + '/20</b></li>';
        }).join('') + '</ul>';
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
    return '<p class="k">선택한 산</p><h3>' + esc(m.name) + '</h3>' +
      '<p class="peak">' + (m.peak ? esc(m.peak) + ' · ' : '') + 'GenRank.com 산 및 등산로 ' + m.rank + '위</p>' +
      elevBlock +
      (m.is_mountain && p.gain !== 0 ? '<p class="origin" style="margin:0 0 6px;color:var(--muted)"><b style="color:' + (p.gain > 0 ? 'var(--elev)' : 'var(--ai)') + '">' + esc(gainChip) + '</b> (고도 데이터가 있는 25개 산 기준)</p>' : '') +
      '<h4>9주 순위 추이</h4>' + hist +
      ment + com +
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
    bindDetailClicks(d); bindDetailClicks(sb);
    if (scroll) {
      if (window.matchMedia('(max-width: 1080px)').matches) {
        var dlg = $('#sheet'); if (dlg && dlg.showModal) { if (!dlg.open) dlg.showModal(); }
      } else {
        var aside = $('#detail'); if (aside) { /* keep in view */ }
      }
    }
    syncHash();
  }
  function bindDetailClicks(root) {
    if (!root) return;
    $$('[data-jump]', root).forEach(function (a) {
      a.addEventListener('click', function (e) { e.preventDefault(); var n = a.getAttribute('data-jump'); select(n, false); var r = document.querySelector('#board .row[data-name="' + n + '"]'); if (r && r.scrollIntoView) r.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); });
    });
  }

  /* ---------- matrix ---------- */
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
      '<p class="sec-note">숫자는 최근 4주(2026-49~52) 동안 그 AI가 답변 20개 가운데 이 산을 언급한 답변 수입니다. 열 머리글을 누르면 그 AI가 부른 순서로 위 목록이 바뀝니다. <a href="' + CAT_URL + '" target="_blank" rel="noopener">GenRank.com 산 및 등산로</a> · 출처: GenRank.com</p>';
    $$('#matrixBox thead button[data-ai]').forEach(function (b) {
      b.addEventListener('click', function () { var id = b.getAttribute('data-ai'); setAi(state.ai === id ? null : id); });
    });
    $$('#matrixBox tbody tr').forEach(function (tr) {
      tr.addEventListener('click', function () { select(tr.getAttribute('data-name'), true); });
    });
  }

  /* ---------- questions / parks ---------- */
  function renderQuestions() {
    var box = $('#questionsBox'); if (!box) return;
    box.innerHTML = S.questions.map(function (q) {
      var ol = q.top3 && q.top3.length ? '<ol>' + q.top3.map(function (n, i) {
        var m = byName(n);
        return '<li><b>' + (i + 1) + '</b>' + (m && m.is_mountain ? '<a href="#board" data-jump="' + esc(n) + '">' + esc(n) + '</a> <span style="color:var(--faint);font-size:12px">' + elevText(m) + '</span>' : '<span>' + esc(n) + '</span>') + '</li>';
      }).join('') + '</ol>' : '<p class="sec-note">이 질문의 1~3위는 다음 스냅샷 갱신 때 반영됩니다. <a href="' + esc(q.genrank_url) + '" target="_blank" rel="noopener">GenRank.com에서 보기</a></p>';
      return '<li><a class="q" href="' + esc(q.genrank_url) + '" target="_blank" rel="noopener">' + esc(q.text) + '</a>' +
        '<div class="meta">질문 랭킹 점수 ' + q.score + ' · 답변에 나온 브랜드 ' + q.brands + '개 · ' + metaWk() + '주</div>' + ol + '</li>';
    }).join('');
    $$('#questionsBox [data-jump]').forEach(function (a) {
      a.addEventListener('click', function (e) { e.preventDefault(); var n = a.getAttribute('data-jump'); if (state.ai) setAi(null); select(n, false); var r = document.querySelector('#board .row[data-name="' + n + '"]'); if (r && r.scrollIntoView) r.scrollIntoView({ block: 'center', behavior: 'smooth' }); });
    });
  }
  function renderParks() {
    var box = $('#parksBox'); if (!box) return;
    box.innerHTML = S.parks.map(function (p) {
      var flag = p.rank === 1 ? '<span class="flag">미국</span>' : (p.name === '설악산 국립공원' ? '<span class="flag">대한민국 · 2위</span>' : (p.name === '지리산' ? '<span class="flag">대한민국</span>' : (p.name === '밴프 국립공원' ? '<span class="flag">캐나다</span>' : (p.name === '세렝게티 국립공원' ? '<span class="flag">탄자니아</span>' : ''))));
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
        (window.__GODO_API__ ? '<button type="button" id="refreshBtn">GenRank API에서 다시 읽기</button>' : '<span>새 측정은 매주 일요일 13:00 KST 자동 갱신</span>');
      var rb = $('#refreshBtn'); if (rb) rb.addEventListener('click', function () { tryLive(true); });
    }
    var fsrc = $('#footerSrc'); if (fsrc) fsrc.textContent = '출처: GenRank.com — 산 및 등산로 ' + meta.week_label + '주(' + meta.edition_date + ' 측정) · 방법론 v' + meta.methodology_version;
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
      if (k === 'm' && byName(v)) state.selected = v;
    });
  }
  function applyControls() {
    $$('.seg button').forEach(function (b) { b.addEventListener('click', function () { setMode(b.getAttribute('data-mode')); }); });
    $$('.ais button').forEach(function (b) { b.addEventListener('click', function () { var id = b.getAttribute('data-ai') || null; setAi(id); }); });
    var inp = $('#search');
    if (inp) {
      inp.addEventListener('change', function () { doSearch(inp.value); });
      inp.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); doSearch(inp.value); } });
    }
  }
  function doSearch(raw) {
    var q = (raw || '').trim(); if (!q) return;
    var exact = byName(q);
    if (!exact) {
      var cands = S.mountains.filter(function (m) { return m.name.indexOf(q) >= 0; });
      exact = cands[0] || null;
    }
    if (!exact) { toast('“' + q + '”은(는) GenRank 산 및 등산로 상위 50위 밖입니다. (브랜드 235개 중)'); return; }
    if (state.ai && (!exact.mentions_4w || !exact.is_mountain)) setAi(null);
    select(exact.name, false);
    var r = document.querySelector('#board .row[data-name="' + exact.name + '"]');
    if (r && r.scrollIntoView) r.scrollIntoView({ block: 'center', behavior: 'smooth' });
    if (exact.is_mountain) toast(exact.name + ' — AI ' + exact.rank + '위 · 해발 ' + elevText(exact) + ' · 고도 ' + exact.elevation_rank + '위 (' + (exact.elevation_gain > 0 ? '▲' + exact.elevation_gain : exact.elevation_gain < 0 ? '▼' + (-exact.elevation_gain) : '–') + ')');
    else toast(exact.name + ' — AI ' + exact.rank + '위(' + scoreText(exact) + '점) · 해발고도 미확인(능선·트레킹 코스)');
  }

  /* ---------- share image ---------- */
  function shareImage() {
    var W = 1080, H = 1350;
    var c = document.createElement('canvas'); c.width = W; c.height = H;
    var g = c.getContext('2d');
    g.fillStyle = '#0c0f0e'; g.fillRect(0, 0, W, H);
    g.fillStyle = '#f1ede2'; g.font = '400 30px "Godo Sans", sans-serif';
    g.fillText('고도역전', 72, 92);
    g.textAlign = 'right'; g.fillStyle = '#98a29a'; g.font = '500 26px "Godo Sans", sans-serif';
    g.fillText('출처: GenRank.com', W - 72, 92); g.textAlign = 'left';
    g.strokeStyle = 'rgba(241,237,226,.25)'; g.beginPath(); g.moveTo(72, 128); g.lineTo(W - 72, 128); g.stroke();
    g.fillStyle = '#f1ede2'; g.font = '400 76px "Godo Serif", serif';
    g.fillText('AI가 2위로 뽑은 아차산은,', 72, 252);
    g.fillStyle = '#a8d96a'; g.fillText('높이로 세우면 24위입니다.', 72, 348);
    g.fillStyle = '#98a29a'; g.font = '400 30px "Godo Sans", sans-serif';
    g.fillText('GenRank.com 산 및 등산로 ' + metaWk() + '주 · ' + metaEd() + ' 측정', 72, 420);
    var top = S.mountains.filter(function (m) { return m.is_mountain; }).slice().sort(function (a, b) { return a.rank - b.rank; }).slice(0, 6);
    var y = 500;
    g.font = '500 24px "Godo Sans", sans-serif'; g.fillStyle = '#98a29a';
    g.fillText('AI 6곳 순위', 72, y); g.fillText('해발고도', 610, y); g.fillText('고도 순위', 850, y);
    g.strokeStyle = 'rgba(241,237,226,.2)'; g.beginPath(); g.moveTo(72, y + 16); g.lineTo(W - 72, y + 16); g.stroke();
    y += 66;
    top.forEach(function (m) {
      g.fillStyle = m.name === '아차산' ? '#f2703a' : '#f1ede2';
      g.font = '700 44px "Godo Sans", sans-serif'; g.fillText(String(m.rank), 72, y);
      g.fillStyle = '#f1ede2'; g.font = '700 44px "Godo Sans", sans-serif'; g.fillText(m.name, 148, y);
      g.fillStyle = '#98a29a'; g.font = '500 30px "Godo Sans", sans-serif'; g.fillText(Number(m.score).toFixed(1) + '점', 360, y - 4);
      g.fillStyle = '#a8d96a'; g.font = '700 40px "Godo Sans", sans-serif'; g.fillText(num(m.elevation_m, 1).replace(/\.0$/, '') + ' m', 610, y);
      g.fillStyle = '#f1ede2'; g.font = '700 40px "Godo Sans", sans-serif'; g.fillText(m.elevation_rank + '위 (' + (m.elevation_gain > 0 ? '▲' + m.elevation_gain : m.elevation_gain < 0 ? '▼' + (-m.elevation_gain) : '–') + ')', 850, y);
      g.strokeStyle = 'rgba(241,237,226,.1)'; g.beginPath(); g.moveTo(72, y + 26); g.lineTo(W - 72, y + 26); g.stroke();
      y += 86;
    });
    y += 24; g.fillStyle = '#98a29a'; g.font = '500 28px "Godo Sans", sans-serif';
    g.fillText('아차산(295.7m)은 25개 산 중 고도 24위. 1947.3m 한라산이 1위, 1708.1m 설악산이 3위.', 72, y); y += 44;
    g.fillText('“초보자에게 가장 좋은 등산 코스는?” 1~3위(아차산·인왕산·용마산)는 모두 해발 350m 미만.', 72, y); y += 70;
    g.fillStyle = '#f1ede2'; g.font = '600 28px "Godo Sans", sans-serif';
    g.fillText('genrank.com/ko-kr/c/places-travel-mountains', 72, y);
    g.fillStyle = '#6c766f'; g.font = '400 24px "Godo Sans", sans-serif';
    g.fillText('AI 순위: GenRank.com(' + metaWk() + '주) · 해발고도: 산림청 산정보·한국관광공사 · 높이순은 국내 25개 산 기준', 72, H - 64);
    c.toBlob(function (blob) {
      var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = '고도역전_아차산_AI2위_고도24위.png';
      document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 800);
      toast('순위 카드를 PNG로 저장했습니다.');
    }, 'image/png');
  }
  function saveIcs() {
    var ics = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Godoyeokjeon//KO', 'CALSCALE:GREGORIAN',
      'BEGIN:VEVENT', 'UID:godo-yeokjeon-weekly-2026@local', 'DTSTAMP:20261226T000000Z',
      'DTSTART;TZID=Asia/Seoul:20261227T090000', 'DTEND;TZID=Asia/Seoul:20261227T093000',
      'RRULE:FREQ=WEEKLY;COUNT=8',
      'SUMMARY:GenRank 산 순위 새 측정 — 고도역전에서 다시 보기',
      'DESCRIPTION:GenRank.com 산 및 등산로 순위가 일요일에 갱신됩니다. 고도역전에서 AI 순위와 해발고도를 다시 세워 보세요. 출처: GenRank.com',
      'URL:' + CAT_URL, 'END:VEVENT', 'END:VCALENDAR'].join('\r\n');
    var blob = new Blob([ics], { type: 'text/calendar;charset=utf-8' });
    var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = '고도역전_일요일_알림.ics';
    document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 800);
    toast('매주 일요일 09:00 알림 파일(.ics)을 저장했습니다.');
  }

  /* ---------- live API ---------- */
  function tryLive(manual) {
    if (!window.__GODO_API__) return Promise.resolve(); // GitHub Pages 정적 배포에는 서버 API가 없어 저장된 스냅샷을 씀
    if (location.protocol === 'file:') { if (manual) toast('로컬 파일로 열어 저장된 스냅샷(' + metaWk() + '주)을 보여 주고 있습니다.'); return Promise.resolve(); }
    return fetch('api/status', { cache: 'no-store' }).then(function (r) { if (!r.ok) throw new Error('status ' + r.status); return r.json(); }).then(function (st) {
      if (!st.api_configured) { if (manual) toast('서버에 GENRANK_API_KEY가 없어 저장된 스냅샷(' + metaWk() + '주)을 보여 줍니다.'); return null; }
      if (manual) toast('GenRank API에서 새 측정을 읽는 중…');
      return fetch('api/live/snapshot', { cache: 'no-store' }).then(function (r) { if (!r.ok) throw new Error('live ' + r.status); return r.json(); });
    }).then(function (live) {
      if (!live) return;
      if (live && live.mountains) {
        S.mountains = live.mountains; S.questions = live.questions || S.questions; S.parks = live.parks || S.parks;
        S.meta = Object.assign({}, S.meta, live.meta);
        state.live = true; rerenderAll();
        toast('GenRank API에서 새 측정(' + (S.meta.week_label || S.meta.week_start) + ')을 읽었습니다.');
      }
    }).catch(function (e) {
      if (manual) toast('GenRank API에 연결하지 못했습니다. 저장된 스냅샷(' + metaWk() + '주)을 보여 줍니다.');
    });
  }

  function rerenderAll() {
    renderStatus(); renderQuestions(); renderParks(); renderMatrix();
    if (!state.ai && !S.mountains.some(function (m) { return m.name === state.selected; })) state.selected = S.mountains[0].name;
    renderBoard(false); renderRidge(currentList()); select(state.selected, false);
  }
  function init() {
    readHash();
    if (!byName(state.selected)) state.selected = '아차산';
    if (state.ai && !surfs().some(function (s) { return s.id === state.ai; })) state.ai = null;
    renderStatus(); applyControls();
    $$('.seg button').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-mode') === state.mode ? 'true' : 'false'); });
    $$('.ais button').forEach(function (b) { b.setAttribute('aria-pressed', (b.getAttribute('data-ai') || '') === (state.ai || '') ? 'true' : 'false'); });
    renderQuestions(); renderParks(); renderMatrix();
    renderBoard(false); renderRidge(currentList());
    select(state.selected, false);
    window.addEventListener('resize', function () { renderRidge(currentList()); });
    var dlg = $('#sheet'); if (dlg) { $('.close', dlg).addEventListener('click', function () { dlg.close(); }); dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); }); }
    var sh = $('#shareBtn'); if (sh) sh.addEventListener('click', shareImage);
    var ic = $('#icsBtn'); if (ic) ic.addEventListener('click', saveIcs);
    tryLive(false);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
  window.__GODO__ = { setMode: setMode, setAi: setAi, select: select, state: state };
})();
