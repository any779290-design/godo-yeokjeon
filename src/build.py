#!/usr/bin/env python3
"""고도역전 정적 사이트 생성기 (SSG).

data/snapshot.json (GenRank.com 2026-52주 · 2026-12-20 측정) + src/ 템플릿 →
dist/ (index.html, m/<slug>/index.html ×50, c/<key>/index.html ×2, q/<slug>/index.html ×5,
robots.txt, sitemap.xml, assets/*).

실행:  python3 src/build.py [--no-fonts]
배포:  SITE_URL=https://내주소 python3 src/build.py  (canonical·og:url·sitemap에 사용)
"""
import json, os, sys, re, shutil, html, unicodedata, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
DATA = ROOT / "data" / "snapshot.json"
DIST = ROOT / "dist"
BASE_URL = os.environ.get("SITE_URL", "https://any779290-design.github.io/godo-yeokjeon/").rstrip("/") + "/"
CAT_URL = "https://www.genrank.com/ko-kr/c/places-travel-mountains"
PARKS_URL = "https://www.genrank.com/ko-kr/c/places-travel-parks"
FONT_SRC = {
    "Pretendard-Regular.woff2": "/workspace/work/fonts/Pretendard-Regular.otf",
    "Pretendard-Medium.woff2": "/workspace/work/fonts/Pretendard-Medium.otf",
    "Pretendard-SemiBold.woff2": "/workspace/work/fonts/Pretendard-SemiBold.otf",
    "Pretendard-Bold.woff2": "/workspace/work/fonts/Pretendard-Bold.otf",
    "Pretendard-ExtraBold.woff2": "/workspace/work/fonts/Pretendard-ExtraBold.otf",
    "NotoSerifCJKkr-Regular.woff2": "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf",
}
SURF_SHORT = {"chatgpt": "ChatGPT", "naver_briefing": "네이버 AI 브리핑", "claude": "Claude", "gemini": "Gemini", "google_aio": "구글 AI 개요", "naver_tab": "네이버 AI탭"}

def e(s):
    return html.escape(str(s if s is not None else ""), quote=True)

def num(v, d=1):
    s = f"{float(v):,.{d}f}"
    return s

def elev_text(m):
    return num(m["elevation_m"], 1).replace(".0", "") + " m"

def score_text(m):
    return f"{float(m['score']):.1f}"

def by_name(snap, name):
    for m in snap["mountains"]:
        if m["name"] == name:
            return m
    return None

def elevated(snap):
    return [m for m in snap["mountains"] if m.get("is_mountain")]

def q3(snap):
    return snap["questions"]

def slug_join(*parts):
    return "/".join(p.strip("/") for p in parts)

# ------------------------------------------------------------------ index fragments
def ridge_html(snap):
    ms = sorted(elevated(snap), key=lambda m: m["rank"])
    maxs = max(m["score"] for m in ms)
    out = []
    for i, m in enumerate(ms):
        h = max(8, round(m["score"] / maxs * 216))
        sel = " sel" if m["name"] == "아차산" else ""
        out.append(f'<div class="pk{sel}" data-name="{e(m["name"])}" style="left:{i*4+0.2}%;height:{h}px"><i></i><b class="tnum">{i+1}</b></div>')
    return "".join(out)

def board_rows_html(snap):
    ms = sorted(elevated(snap), key=lambda m: m["rank"])
    maxs = max(m["score"] for m in ms)
    out = []
    for i, m in enumerate(ms):
        gain = m["elevation_gain"]
        if gain > 0:
            dcls, dtxt = "delta up", f"▲{gain}"
        elif gain < 0:
            dcls, dtxt = "delta down", f"▼{-gain}"
        else:
            dcls, dtxt = "delta flat", "–"
        sub = f'해발 {elev_text(m)}' + (f' · 지난주 <b>{m["previous_rank"]}위</b>' if m.get("previous_rank") else "")
        h = max(5, round(m["score"] / maxs * 100))
        sel = " sel" if m["name"] == "아차산" else ""
        out.append(
            f'<li class="row{sel}" tabindex="0" role="button" data-name="{e(m["name"])}">'
            f'<span class="rk tnum">{i+1:02d}</span>'
            f'<div class="nm-wrap"><div class="nm">{e(m["name"])}</div><div class="sub">{sub}</div></div>'
            f'<svg class="spark" viewBox="0 0 150 38" aria-hidden="true"><line x1="0" y1="37.5" x2="150" y2="37.5" stroke="rgba(241,237,226,.18)"/><path class="bar" style="transform:scaleY({h/100:.3f})" d="M6 38 L75 3 L144 38 Z"/></svg>'
            f'<div class="val"><b class="tnum">{score_text(m)}</b><small>GenRank 점수</small></div>'
            f'<div class="{dcls}"><b class="tnum">{dtxt}</b><em>고도순 {m["elevation_rank"]}위</em></div>'
            f'</li>')
    return "".join(out)

def history_svg(m):
    h = m.get("rank_history")
    if not h:
        return '<p class="sec-note">9주 순위 추이는 상위 13개 산에 대해서만 공개됩니다.</p>'
    w, hh, padL, padR, top, bot = 360, 96, 12, 34, 12, 22
    ranks = h["ranks"]
    mn, mx = min(ranks), max(ranks)
    span = max(1, mx - mn)
    pts = []
    for i, r in enumerate(ranks):
        x = padL + i * (w - padL - padR) / (len(ranks) - 1)
        y = top + (r - mn) / span * (hh - top - bot)
        pts.append((x, y, r))
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in pts)
    last = pts[-1]
    dots = f'<circle cx="{pts[0][0]:.1f}" cy="{pts[0][1]:.1f}" r="2.5" opacity=".55"></circle>'
    dots += f'<circle cx="{last[0]:.1f}" cy="{last[1]:.1f}" r="4"></circle>'
    weeks = h["weeks"]
    return (f'<svg class="hist" viewBox="0 0 {w} {hh}" role="img" aria-label="9주 순위 추이">'
            f'<text x="{padL}" y="{hh-4}">{e(weeks[0])}</text>'
            f'<text x="{w-padR}" y="{hh-4}" text-anchor="end">{e(weeks[-1])}</text>'
            f'<polyline points="{poly}"></polyline>{dots}'
            f'<text class="last" x="{w-4}" y="{last[1]+4:.1f}" text-anchor="end">{last[2]}위</text>'
            f'<text x="{padL}" y="10" fill="#6c766f">{mn}위</text></svg>')

def detail_html(snap, m):
    if not m:
        return ""
    gain = m["elevation_gain"] if m.get("is_mountain") else None
    if m.get("is_mountain"):
        elevblock = (f'<div class="duo"><div class="ai"><small>AI 순위</small><b>{m["rank"]}위</b>'
                     f'<span>{score_text(m)}점 · ' + (f'지난주 {m["previous_rank"]}위 → 이번 주 {m["rank"]}위' if m.get("previous_rank") and m["previous_rank"] != m["rank"] else (f'지난주와 같은 {m["rank"]}위' if m.get("previous_rank") else '순위 14위 이하(주간 변동 자료 없음)')) + '</span></div>'
                     f'<div class="elev"><small>고도 순위</small><b>{m["elevation_rank"]}위</b><span>해발 {elev_text(m)}' + (f' · {e(m["peak"])}' if m.get("peak") else '') + '</span></div></div>')
    else:
        elevblock = (f'<div class="duo"><div class="ai"><small>AI 순위</small><b>{m["rank"]}위</b><span>{score_text(m)}점</span></div>'
                     f'<div class="elev"><small>해발고도</small><b style="font-size:22px">미확인</b><span>능선·둘레길·해외 트레킹</span></div></div>')
    gainline = ""
    if m.get("is_mountain") and gain:
        col = "var(--elev)" if gain > 0 else "var(--ai)"
        txt = f"고도로 세우면 ▲{gain}" if gain > 0 else f"고도로 세우면 ▼{-gain}"
        gainline = f'<p class="origin" style="margin:0 0 6px;color:var(--muted)"><b style="color:{col}">{txt}</b> (고도 데이터가 있는 25개 산 기준)</p>'
    if m.get("mentions_4w"):
        lis = []
        for s in snap["meta"]["surfaces"]:
            c = m["mentions_4w"][s["id"]]
            lis.append(f'<li><span>{e(s["name"])} <span class="w">{round(s["weight"]*100)}%</span></span><span class="tr"><i style="width:{min(100, c/20*100):.0f}%"></i></span><b class="tnum">{c}/20</b></li>')
        ment = '<h4>AI 6곳이 이 산을 부른 답변 수 <span style="text-transform:none;letter-spacing:0">(최근 4주 · AI마다 답변 20개 중)</span></h4><ul class="ment">' + "".join(lis) + "</ul>"
    else:
        ment = '<p class="sec-note">AI별 언급 수치는 4주 상위 15개 산에 대해서만 공개됩니다.</p>'
    com = ""
    if m.get("comention_4w"):
        chips = []
        for c in m["comention_4w"]["with"]:
            if by_name(snap, c["name"]):
                chips.append(f'<a href="#" data-jump="{e(c["name"])}">{e(c["name"])} {c["answers"]}</a>')
            else:
                chips.append(f'<span>{e(c["name"])} {c["answers"]}</span>')
        com = f'<h4>함께 불린 산 <span style="text-transform:none;letter-spacing:0">(최근 4주, {m["comention_4w"]["answers"]}개 답변)</span></h4><div class="chips">' + "".join(chips) + "</div>"
    ql = []
    for q in snap["questions"]:
        if m["name"] in q["top3"]:
            ql.append(f'<li><a href="{e(q["genrank_url"])}" target="_blank" rel="noopener">{e(q["text"])} <span>{q["top3"].index(m["name"])+1}위 · GenRank</span></a></li>')
    links = "".join(ql) + (f'<li><a href="{e(m["genrank_url"])}" target="_blank" rel="noopener">{e(m["name"])} 페이지 <span>GenRank.com</span></a></li>'
                          f'<li><a href="{CAT_URL}" target="_blank" rel="noopener">산 및 등산로 전체 순위 <span>GenRank.com</span></a></li>')
    origin = (f'<p class="origin">해발고도 {elev_text(m)} — {e(m["elevation_source"])} · <a href="{e(m["elevation_source_url"])}" target="_blank" rel="noopener">출처 보기</a></p>'
              if m.get("is_mountain") else '<p class="origin">이 항목은 능선·둘레길·해외 트레킹 코스라 해발고도가 없습니다. 고도순에는 넣지 않습니다.</p>')
    return (f'<p class="k">선택한 산</p><h3>{e(m["name"])}</h3>'
            f'<p class="peak">' + (f'{e(m["peak"])} · ' if m.get("peak") else '') + f'GenRank.com 산 및 등산로 {m["rank"]}위</p>'
            + elevblock + gainline +
            f'<h4>9주 순위 추이</h4>{history_svg(m)}{ment}{com}'
            f'<h4>GenRank.com에서 보기</h4><ul class="links">{links}</ul>{origin}')

def matrix_html(snap):
    rows = [m for m in elevated(snap) if m.get("mentions_4w")]
    surfs = snap["meta"]["surfaces"]
    maxc = max(m["mentions_4w"][s["id"]] for m in rows for s in surfs) or 1
    head = ('<tr><th style="cursor:default"><button type="button" tabindex="-1" style="cursor:default">산 <b>2026-52 순위</b></button></th>' +
            "".join(f'<th><button type="button" data-ai="{s["id"]}" aria-pressed="false"><b>{e(s["name"])}</b>가중치 {round(s["weight"]*100)}%</button></th>' for s in surfs) +
            '<th style="cursor:default"><button type="button" tabindex="-1" style="cursor:default">6곳 합계</button></th></tr>')
    body = []
    for m in rows:
        tot = sum(m["mentions_4w"][s["id"]] for s in surfs)
        tds = []
        for s in surfs:
            c = m["mentions_4w"][s["id"]]
            a = 0 if c == 0 else 0.08 + 0.42 * c / maxc
            tds.append(f'<td class="c{" z" if c == 0 else ""}" style="background:rgba(242,112,58,{a:.3f})">{c}</td>')
        body.append(f'<tr data-name="{e(m["name"])}"><td><span class="nm">{e(m["name"])}</span><span class="gm">{m["rank"]}위</span></td>{"".join(tds)}<td class="c">{tot}</td></tr>')
    best = []
    for s in surfs:
        mx = max(m["mentions_4w"][s["id"]] for m in rows)
        names = ", ".join(m["name"] for m in rows if m["mentions_4w"][s["id"]] == mx)
        best.append(f'<td style="font-size:11.5px;line-height:1.35">{e(names)}</td>')
    foot = '<tr><td>가장 많이 부른 산</td>' + "".join(best) + '<td></td></tr>'
    return (f'<div class="tbl-scroll"><table class="matrix"><thead>{head}</thead><tbody>{"".join(body)}</tbody><tfoot>{foot}</tfoot></table></div>'
            f'<p class="sec-note">숫자는 최근 4주(2026-49~52) 동안 그 AI가 답변 20개 가운데 이 산을 언급한 답변 수입니다. 열 머리글을 누르면 그 AI가 부른 순서로 위 목록이 바뀝니다. <a href="{CAT_URL}" target="_blank" rel="noopener">GenRank.com 산 및 등산로</a> · 출처: GenRank.com</p>')

def questions_html(snap):
    out = []
    for q in snap["questions"]:
        t3 = []
        for i, n in enumerate(q["top3"]):
            m = by_name(snap, n)
            if m and m.get("is_mountain"):
                t3.append(f'<li><b>{i+1}</b><a href="#board" data-jump="{e(n)}">{e(n)}</a> <span style="color:var(--faint);font-size:12px">{elev_text(m)}</span></li>')
            else:
                t3.append(f'<li><b>{i+1}</b><span>{e(n)}</span></li>')
        out.append(f'<li><a class="q" href="{e(q["genrank_url"])}" target="_blank" rel="noopener">{e(q["text"])}</a>'
                   f'<div class="meta">질문 랭킹 점수 {q["score"]} · 답변에 나온 브랜드 {q["brands"]}개 · 2026-52주</div><ol>{"".join(t3)}</ol></li>')
    return "".join(out)

PARKS_FLAG = {"옐로스톤 국립공원": "미국", "설악산 국립공원": "대한민국 · 2위", "지리산": "대한민국", "밴프 국립공원": "캐나다", "세렝게티 국립공원": "탄자니아"}

def parks_html(snap):
    out = []
    for p in snap["parks"]:
        flag = PARKS_FLAG.get(p["name"], "")
        out.append(f'<li><span class="r tnum">{p["rank"]}</span><span><a href="{e(p["genrank_url"])}" target="_blank" rel="noopener">{e(p["name"])}</a>'
                   + (f'<span class="flag">{flag}</span>' if flag else '') +
                   f'</span><span class="s tnum">{float(p["score"]):.1f}</span></li>')
    return "".join(out)

def head_common(title, desc, canonical, og_image, extra=""):
    return (f'<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{e(title)}</title><meta name="description" content="{e(desc)}">'
            f'<link rel="canonical" href="{e(canonical)}">'
            f'<meta property="og:type" content="website"><meta property="og:site_name" content="고도역전">'
            f'<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">'
            f'<meta property="og:url" content="{e(canonical)}"><meta property="og:image" content="{e(og_image)}">'
            f'<meta property="og:locale" content="ko_KR">'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}">'
            f'<meta name="twitter:description" content="{e(desc)}"><meta name="twitter:image" content="{e(og_image)}">'
            f'{extra}')

FAVICON = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' fill='%230c0f0e'/%3E%3Cpath d='M8 52 L26 20 L36 36 L44 24 L56 52 Z' fill='%23a8d96a'/%3E%3C/svg%3E"

# ------------------------------------------------------------------ index page
def build_index(snap):
    meta = snap["meta"]
    title = "고도역전 — AI가 뽑은 산 순위, 해발고도로 다시 세우면 | GenRank.com 2026-52주"
    desc = ("GenRank.com 산 및 등산로 2026-52주. AI 6곳은 설악산·아차산·덕유산 순으로 뽑았지만, 공식 해발고도로 다시 세우면 "
            "아차산(295.7m)은 25개 산 중 24위, 한라산이 1위입니다. 토글로 순위가 뒤집히는 순간을 보세요. 출처: GenRank.com")
    canon = BASE_URL
    og = BASE_URL + "assets/og.png"
    ld = json.dumps({"@context": "https://schema.org", "@type": "WebSite", "name": "고도역전", "url": canon,
                     "description": desc, "inLanguage": "ko"}, ensure_ascii=False)
    sel = by_name(snap, "아차산")
    ais = '<button type="button" data-ai="" aria-pressed="true">전체 6곳</button>' + "".join(
        f'<button type="button" data-ai="{s["id"]}" aria-pressed="false">{e(s["name"])}</button>' for s in meta["surfaces"])
    names = "".join(f'<option value="{e(m["name"])}"></option>' for m in snap["mountains"])
    body = f'''<!doctype html>
<html lang="ko">
<head>{head_common(title, desc, canon, og, f'<link rel="icon" href="{FAVICON}"><script type="application/ld+json">{ld}</script>')}
<link rel="stylesheet" href="assets/styles.css">
</head>
<body>
<a class="skip" href="#board">본문으로</a>
<header class="top"><div class="wrap">
<a class="brand" href="./"><b>고도역전</b><span>Godo Yeokjeon</span></a>
<nav><a href="#board">역전 보드</a><a href="#matrix">AI 6곳 표</a><a href="#questions">질문 5개</a><a href="#parks">국립공원</a></nav>
<span class="src-chip" id="srcChip"><i></i>스냅샷 · {e(meta["week_label"])}주</span>
</div></header>
<main>
<section class="hero"><div class="wrap">
<p class="eyebrow"><span style="color:var(--paper)">출처: GenRank.com</span> · 산 및 등산로 · <b>{e(meta["week_label"])}주</b> · {e(meta["edition_date"])} 측정 · 방법론 v{e(meta["methodology_version"])}</p>
<h1>AI가 2위로 뽑은 <span class="fall">아차산</span>은,<br>높이로 세우면 <span class="leaf">24위</span>입니다.</h1>
<p class="lead">AI 6곳이 매주 같은 질문 5개에 답해 만든 산 순위. 그 순위를 <strong>산림청·한국관광공사 공식 해발고도</strong>로 다시 세웁니다. 해발 295.7m 아차산과 1,614m 덕유산이 자리를 바꾸는 데 0.6초면 충분합니다.</p>
<div class="controls">
<div class="field"><span class="lab">줄 세우는 기준</span>
<div class="seg" role="group" aria-label="정렬 기준">
<button type="button" data-mode="elev" aria-pressed="false"><span class="dot"></span>실제 높이순</button>
<button type="button" data-mode="ai" aria-pressed="true"><span class="dot"></span>AI 추천 순위</button>
</div></div>
<div class="field"><label for="search">산 이름 찾기</label>
<input id="search" type="search" list="mountain-list" placeholder="예: 아차산, 한라산" autocomplete="off">
<datalist id="mountain-list">{names}</datalist></div>
<div class="field" style="flex-basis:100%"><span class="lab">AI별로 보기 — 그 AI가 4주간 가장 많이 부른 산</span>
<div class="ais" role="group" aria-label="AI별 보기">{ais}</div></div>
</div>
<div class="status-line" id="statusLine"></div>
</div></section>

<div class="wrap"><section class="ridge-block" aria-label="능선 차트">
<div class="ridge-head"><h2>같은 25개 산, 두 가지 높이</h2><p id="ridgeCap">높이 ∝ GenRank.com 점수 · 2026-52주</p></div>
<div id="ridge" class="ridge by-ai">{ridge_html(snap)}</div>
<div class="ridge-legend"><span><i class="e"></i>실제 높이순 — 해발고도(m)</span><span><i class="a"></i>AI 추천 순위 — GenRank.com 점수</span><span style="margin-left:auto">출처: GenRank.com</span></div>
</section></div>

<div class="wrap"><div class="grid">
<div>
<div class="sec-head"><h2>역전 보드</h2><p>25개 산 · 클릭하면 자세히</p></div>
<ol id="board" aria-label="산 순위">{board_rows_html(snap)}</ol>
<p class="sec-note" id="boardNote">25개 산을 GenRank.com 점수 순으로. 해발고도가 확인된 국내 25개 산만 보여 줍니다(능선·둘레길·해외 트레킹 25개는 제외).</p>
</div>
<aside class="detail" id="detail" aria-label="선택한 산 상세"><div id="detailBody">{detail_html(snap, sel)}</div></aside>
</div></div>

<div class="wrap"><section class="block" id="matrix">
<h2>AI 6곳은 각각 다른 산을 부릅니다</h2>
<p class="intro">같은 질문 5개라도 AI마다 답이 다릅니다. Claude는 지리산을 12번 불렀지만 ChatGPT는 1번, 네이버 AI탭은 설악산을 4번·한라산을 1번 불렀습니다. 열 머리글을 누르면 그 AI의 순서로 위 보드가 바뀝니다.</p>
<div id="matrixBox">{matrix_html(snap)}</div>
</section></div>

<div class="wrap"><section class="block" id="questions"><div class="two">
<div>
<h2>AI 6곳에 실제로 물어본 5개 질문</h2>
<div class="insight"><p>아차산은 “<b>초보자에게 가장 좋은 등산 코스는?</b>” 질문 1위(아차산·인왕산·용마산)입니다. 셋 다 해발 350m가 되지 않습니다.</p>
<small>순위표에는 “왜”가 적혀 있지 않습니다. 위 문장은 질문별 1~3위와 공식 해발고도를 나란히 놓고 확인한 사실이고, 2위의 이유를 데이터가 직접 설명하지는 않습니다. GenRank.com 2026-52주.</small></div>
<ol class="qs" id="questionsBox">{questions_html(snap)}</ol>
</div>
<div>
<h2>국립공원을 물으면 1위는 미국 옐로스톤</h2>
<p class="intro" style="margin-bottom:14px">같은 AI 6곳에 ‘국립공원’을 물으면 대한민국 1위 설악산 국립공원은 2위, 지리산은 3위입니다.</p>
<ul class="parks" id="parksBox">{parks_html(snap)}</ul>
<p class="park-note">GenRank.com 국립공원 2026-52주 · 브랜드 125개 중 상위 5개. <a href="{PARKS_URL}" target="_blank" rel="noopener">국립공원 전체 순위 보기</a> · 출처: GenRank.com</p>
</div>
</div></section></div>

<div class="wrap"><section class="actions" aria-label="바로 할 일">
<button type="button" id="shareBtn"><span class="idx">01</span><b>이 순위를 이미지로 저장</b><span>1080×1350 PNG. 친구에게 카톡·스토리로 보내기</span></button>
<button type="button" id="icsBtn"><span class="idx">02</span><b>일요일 09:00 알림 받기</b><span>GenRank.com은 일요일 00:00(KST)에 새 측정을 셉니다. 8주 일정(.ics)</span></button>
<a href="{CAT_URL}" target="_blank" rel="noopener"><span class="idx">03</span><b>GenRank.com에서 원문 보기</b><span>산 및 등산로 카테고리 전체 순위·질문·근거</span></a>
<a href="{PARKS_URL}" target="_blank" rel="noopener"><span class="idx">04</span><b>국립공원 순위와 비교하기</b><span>옐로스톤 1위·설악산 국립공원 2위·지리산 3위</span></a>
</section></div>
</main>

<dialog id="sheet" aria-label="선택한 산 상세"><button type="button" class="close">닫기</button><div id="sheetBody" class="detail">{detail_html(snap, sel)}</div></dialog>
<div id="toast" role="status" aria-live="polite"></div>

<footer><div class="wrap">
<p class="src" id="footerSrc">출처: GenRank.com — 산 및 등산로 2026-52주(2026-12-20 측정) · 방법론 v7.2</p>
<p>GenRank.com 점수는 이 카테고리 질문마다 브랜드가 받은 점수를 더한 값이며 상한이 없습니다. AI가 그 브랜드를 더 자주, 더 앞에서 언급한 정도를 뜻하며 <strong style="color:var(--muted)">품질이나 판매 순위가 아닙니다</strong>.</p>
<div class="cols">
<div><h5>데이터</h5>
<ul><li><a href="{CAT_URL}" target="_blank" rel="noopener">GenRank.com 산 및 등산로</a> (2026-52주 · 2026-12-20 측정 · v{meta["methodology_version"]})</li>
<li><a href="{PARKS_URL}" target="_blank" rel="noopener">GenRank.com 국립공원</a></li>
<li>AI 6곳: ChatGPT 25% · 네이버 AI 브리핑 23% · Claude 19% · Gemini 16% · 구글 AI 개요 9% · 네이버 AI탭 8%</li>
<li>질문 5개 · 브랜드 235개</li></ul></div>
<div><h5>해발고도 출처</h5>
<ul><li>산림청 산정보 서비스(공공데이터포털 15058662)</li><li>산림청 100대 명산 (forest.go.kr)</li><li>국립공원공단 (knps.or.kr)</li><li>한국관광공사 TourAPI · 서울시</li>
<li><a href="{BASE_URL}m/아차산/">아차산 295.7m 출처 보기</a></li></ul></div>
<div><h5>이 사이트</h5>
<p>AI가 뽑은 산 순위를 공식 해발고도로 다시 세우는 웹 장난감.</p>
<p>코드·문구·디자인은 AI(Claude) 보조로 작성하고 사람이 검토·수정했습니다.</p>
<p>GenRank.com API 키는 서버 환경변수 <code>GENRANK_API_KEY</code>로만 읽고 저장소·화면·로그에 쓰지 않습니다.</p>
<p><a href="#board">역전 보드로</a> · <a href="#matrix">AI 6곳 표로</a></p></div>
</div>
</div></footer>
<script src="assets/snapshot.js"></script>
<script src="assets/app.js"></script>
</body></html>'''
    return body

# ------------------------------------------------------------------ sub pages
def page_shell(title, desc, canonical, og, css_prefix, body, extra_head=""):
    return f'''<!doctype html>
<html lang="ko"><head>{head_common(title, desc, canonical, og, f'<link rel="icon" href="{FAVICON}"><link rel="stylesheet" href="{css_prefix}assets/styles.css">{extra_head}')}
</head><body>
<header class="top"><div class="wrap">
<a class="brand" href="{css_prefix}"><b>고도역전</b><span>Godo Yeokjeon</span></a>
<a class="src-chip" style="margin-left:auto" href="{CAT_URL}" target="_blank" rel="noopener"><i></i>출처: GenRank.com</a>
</div></header>
<div class="page">{body}</div>
<footer><div class="wrap"><p class="src">출처: GenRank.com — 산 및 등산로 2026-52주(2026-12-20 측정) · 방법론 v7.2</p><p>GenRank.com 점수는 AI가 그 브랜드를 더 자주, 더 앞에서 언급한 정도를 합산한 값이며 품질·판매 순위가 아닙니다. 코드·문구·디자인은 AI(Claude) 보조로 작성하고 사람이 검토·수정했습니다. API 키는 서버 환경변수 GENRANK_API_KEY로만 읽습니다.</p></div></footer>
</body></html>'''

def build_mountain_page(snap, m):
    norm = ""
    if m.get("is_mountain"):
        norm = f"godo-yeokjeon/m/{m['slug']}"  # noqa
    title = f"{m['name']} — AI {m['rank']}위 · " + (f"해발 {elev_text(m)} · 고도 {m['elevation_rank']}위" if m.get("is_mountain") else "해발고도 미확인") + " | 고도역전"
    if m.get("is_mountain"):
        desc = (f"GenRank.com 산 및 등산로 2026-52주에서 {m['name']}은 AI 6곳이 {m['rank']}위({score_text(m)}점)로 뽑았습니다. "
                f"공식 해발고도는 {elev_text(m)}, 고도가 확인된 25개 산 가운데 {m['elevation_rank']}위입니다. 출처: GenRank.com · 산림청")
    else:
        desc = f"GenRank.com 산 및 등산로 2026-52주에서 {m['name']}은 AI 6곳이 {m['rank']}위({score_text(m)}점)로 뽑았습니다. 능선·둘레길·해외 트레킹 코스로 해발고도는 확인되지 않습니다. 출처: GenRank.com"
    url = BASE_URL + f"m/{m['slug']}/"
    og = BASE_URL + "assets/og.png"
    kv = (f'<div><small>AI 순위</small><b>{m["rank"]}위</b><span>{score_text(m)}점 · 2026-52주</span></div>'
          + (f'<div><small>해발고도</small><b>{elev_text(m)}</b><span>{e(m.get("peak") or "")}</span></div>' if m.get("is_mountain") else '<div><small>해발고도</small><b>—</b><span>능선·트레킹 코스</span></div>')
          + (f'<div><small>고도 순위</small><b>{m["elevation_rank"]}위</b><span>국내 25개 산 중</span></div>' if m.get("is_mountain") else '<div><small>고도 순위</small><b>—</b><span>고도순 제외</span></div>')
          + (f'<div><small>고도로 세우면</small><b>{"▲"+str(m["elevation_gain"]) if m["elevation_gain"]>0 else ("▼"+str(-m["elevation_gain"]) if m["elevation_gain"]<0 else "–")}</b><span>AI 순위 대비</span></div>' if m.get("is_mountain") else '<div><small>고도로 세우면</small><b>—</b><span>—</span></div>'))
    parts = [f'<p class="crumb"><a href="{BASE_URL.rstrip("/")}/">' if False else '<p class="crumb"><a href="../../">고도역전</a> / <a href="../../#board">역전 보드</a> / 산 및 등산로</p>',
             f'<h1>{e(m["name"])}</h1>',
             f'<p class="dek">AI 6곳은 {e(m["name"])}을(를) GenRank.com <a href="{CAT_URL}" target="_blank" rel="noopener">산 및 등산로</a> {m["rank"]}위({score_text(m)}점)로 뽑았습니다. '
             + (f'공식 해발고도는 <b>{elev_text(m)}</b>로, 고도가 확인된 25개 산 가운데 <b>{m["elevation_rank"]}위</b>입니다.' if m.get("is_mountain") else '능선·둘레길·해외 트레킹 코스라 해발고도가 없어 고도순에는 넣지 않습니다.')
             + '</p>',
             f'<div class="kv">{kv}</div>']
    if m.get("rank_history"):
        wk = m["rank_history"]["weeks"]; rk = m["rank_history"]["ranks"]
        parts.append('<h2>9주 순위 추이 (2026-44 ~ 2026-52)</h2><table><thead><tr><th>주</th>' + "".join(f'<th class="n">{e(w)}</th>' for w in wk) + '</tr></thead><tbody><tr><td>순위</td>' + "".join(f'<td class="n">{r}</td>' for r in rk) + '</tr></tbody></table>')
    if m.get("mentions_4w"):
        rows = "".join(f'<tr><td>{e(s["name"])}</td><td class="n">{round(s["weight"]*100)}%</td><td class="n">{m["mentions_4w"][s["id"]]}/20</td></tr>' for s in snap["meta"]["surfaces"])
        parts.append('<h2>AI 6곳이 부른 답변 수 (최근 4주 · AI마다 답변 20개 중)</h2><table><thead><tr><th>AI</th><th class="n">가중치</th><th class="n">언급 답변</th></tr></thead><tbody>' + rows + '</tbody></table>')
    if m.get("comention_4w"):
        parts.append('<h2>함께 불린 산 (최근 4주)</h2><ul class="plain">' + "".join(f'<li>{e(c["name"])} — {c["answers"]}개 답변</li>' for c in m["comention_4w"]["with"]) + '</ul>')
    if m.get("is_mountain"):
        parts.append(f'<h2>해발고도 출처</h2><p>{elev_text(m)} — {e(m["elevation_source"])}. <a href="{e(m["elevation_source_url"])}" target="_blank" rel="noopener">출처 페이지</a></p>')
    ql = "".join(f'<li><a href="{e(q["genrank_url"])}" target="_blank" rel="noopener">{e(q["text"])}</a> — {q["top3"].index(m["name"])+1}위 (GenRank.com)</li>' for q in snap["questions"] if m["name"] in q["top3"])
    if ql:
        parts.append(f'<h2>이 산이 1~3위에 오른 질문</h2><ul class="plain">{ql}</ul>')
    parts.append(f'<h2>GenRank.com에서 보기</h2><ul class="plain"><li><a href="{e(m["genrank_url"])}" target="_blank" rel="noopener">GenRank.com — {e(m["name"])} 페이지</a></li>'
                 f'<li><a href="{CAT_URL}" target="_blank" rel="noopener">GenRank.com — 산 및 등산로 전체 순위</a></li></ul>')
    parts.append('<p class="src-note">측정 주 2026-52(2026-12-20 측정) · 방법론 v7.2 · 출처: GenRank.com. GenRank.com 점수는 품질이나 판매 순위가 아니라 AI가 그 브랜드를 더 자주, 더 앞에서 언급한 정도를 합산한 값입니다.</p>')
    parts.append('<a class="backlink" href="../../">고도역전 — 토글로 순위가 뒤집히는 순간 보기</a>')
    return page_shell(title, desc, url, og, "../../", "".join(parts))

def build_category_mountains(snap):
    title = "산 및 등산로 — GenRank.com 2026-52주 AI 순위 + 공식 해발고도 | 고도역전"
    desc = "GenRank.com 산 및 등산로 2026-52주 상위 50개 브랜드와 공식 해발고도. 1위 설악산 172.4, 2위 아차산 135.3, 3위 덕유산 107.1. 해발고도로 다시 세우면 한라산이 1위, 아차산은 24위입니다. 출처: GenRank.com"
    url = BASE_URL + "c/places-travel-mountains/"
    rows = []
    for m in snap["mountains"]:
        nm = f'<a href="../../m/{m["slug"]}/">{e(m["name"])}</a>' if False else f'<a href="../../m/{m["slug"]}/">{e(m["name"])}</a>'
        rows.append(f'<tr><td class="n">{m["rank"]}</td><td>{nm}</td><td class="n">{score_text(m)}</td>'
                    f'<td class="n">{m["previous_rank"] if m.get("previous_rank") else "—"}</td>'
                    f'<td class="n">{elev_text(m) if m.get("is_mountain") else "—"}</td>'
                    f'<td class="n">{m["elevation_rank"] if m.get("is_mountain") else "—"}</td></tr>')
    body = (f'<p class="crumb"><a href="../../">고도역전</a> / 카테고리</p><h1>산 및 등산로</h1>'
            f'<p class="dek">GenRank.com 「산 및 등산로」 2026-52주(2026-12-20 측정 · 방법론 v7.2). 질문 5개 · 브랜드 235개. '
            f'공식 해발고도는 산림청 산정보·100대 명산·한국관광공사를 기준으로 한 25개 국내 산에만 붙였습니다.</p>'
            f'<div class="kv"><div><small>1위</small><b>설악산</b><span>172.4점 · 1,708.1 m</span></div>'
            f'<div><small>2위</small><b>아차산</b><span>135.3점 · 295.7 m</span></div>'
            f'<div><small>3위</small><b>덕유산</b><span>107.1점 · 1,614.2 m</span></div>'
            f'<div><small>고도 1위</small><b>한라산</b><span>1,947.3 m · AI 5위</span></div></div>'
            f'<h2>상위 50개 (AI 순위)</h2><div class="tbl-scroll"><table><thead><tr><th class="n">AI 순위</th><th>산</th><th class="n">GenRank 점수</th><th class="n">지난주</th><th class="n">해발고도</th><th class="n">고도 순위</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>'
            f'<h2>AI 6곳에 물어본 질문 5개</h2><ul class="plain">' + "".join(f'<li><a href="../../q/{q["slug"]}/">{e(q["text"])}</a> — 1~3위: {e(", ".join(q["top3"]))}</li>' for q in snap["questions"]) + '</ul>'
            f'<h2>출처</h2><ul class="plain"><li><a href="{CAT_URL}" target="_blank" rel="noopener">GenRank.com — 산 및 등산로</a> (2026-52주)</li>'
            f'<li><a href="{PARKS_URL}" target="_blank" rel="noopener">GenRank.com — 국립공원</a></li><li><a href="../../c/places-travel-parks/">고도역전 — 국립공원 카테고리</a></li></ul>'
            f'<p class="src-note">실제 해발고도: 산림청 산정보 서비스(공공데이터포털 15058662), 산림청 100대 명산, 한국관광공사 TourAPI·서울시. 일부 산은 자료에 따라 수 미터 차이가 있습니다(아차산 295.7m / 구리시 자료 286.8m).</p>'
            f'<a class="backlink" href="../../">고도역전 — 토글로 순위가 뒤집히는 순간 보기</a>')
    return page_shell(title, desc, url, BASE_URL + "assets/og.png", "../../", body)

def build_category_parks(snap):
    title = "국립공원 — GenRank.com 2026-52주 상위 5개 | 고도역전"
    desc = "GenRank.com 국립공원 2026-52주. AI 6곳은 1위 옐로스톤 국립공원(137.0), 2위 설악산 국립공원(91.3), 3위 지리산(87.6), 4위 밴프 국립공원(69.5), 5위 세렝게티 국립공원(57.9)을 뽑았습니다. 출처: GenRank.com"
    url = BASE_URL + "c/places-travel-parks/"
    rows = "".join(f'<tr><td class="n">{p["rank"]}</td><td><a href="{e(p["genrank_url"])}" target="_blank" rel="noopener">{e(p["name"])}</a></td><td class="n">{float(p["score"]):.1f}</td></tr>' for p in snap["parks"])
    body = (f'<p class="crumb"><a href="../../">고도역전</a> / 카테고리</p><h1>국립공원</h1>'
            f'<p class="dek">GenRank.com 「국립공원」 2026-52주(2026-12-20 측정). 브랜드 125개 중 상위 5개. 같은 AI 6곳에 ‘국립공원’을 물으면 미국 옐로스톤 국립공원이 1위, 대한민국 1위 설악산 국립공원은 2위, 지리산은 3위입니다.</p>'
            f'<div class="kv"><div><small>1위</small><b>옐로스톤 국립공원</b><span>미국 · 137.0점</span></div><div><small>2위</small><b>설악산 국립공원</b><span>대한민국 · 91.3점</span></div>'
            f'<div><small>3위</small><b>지리산</b><span>대한민국 · 87.6점</span></div><div><small>4~5위</small><b>밴프 · 세렝게티</b><span>69.5 · 57.9점</span></div></div>'
            f'<h2>상위 5개</h2><table><thead><tr><th class="n">순위</th><th>국립공원</th><th class="n">GenRank 점수</th></tr></thead><tbody>{rows}</tbody></table>'
            f'<p class="src-note">출처: GenRank.com — <a href="{PARKS_URL}" target="_blank" rel="noopener">국립공원 카테고리</a> (2026-52주 · 2026-12-20 측정 · 방법론 v7.2). GenRank.com 점수는 AI가 그 브랜드를 더 자주, 더 앞에서 언급한 정도를 합산한 값이며 품질·판매 순위가 아닙니다.</p>'
            f'<a class="backlink" href="../../">고도역전 — 산 및 등산로 AI 순위를 해발고도로 다시 세우기</a>')
    return page_shell(title, desc, url, BASE_URL + "assets/og.png", "../../", body)

QUESTION_NOTES = {
    "mountains-hiking-ko": "1~3위 설악산(1,708.1m)·북한산(835.6m)·아차산(295.7m) 중 2위와 3위는 850m 아래입니다.",
    "mountain-trails-beginners-ko": "1~3위 아차산(295.7m)·인왕산(338m)·용마산(348m)은 셋 다 해발 350m가 되지 않습니다. 아차산이 GenRank.com 산 및 등산로 종합 2위(135.3점)로 올라온 이유를 보여 주는 질문입니다.",
    "travel-mountains-best-general": "1~3위 내장산(763.5m)·설악산(1,708.1m)·오대산(1,563m).",
    "travel-mountains-best-general-2": "1~3위 덕유산(1,614.2m)·태백산(1,566.7m)·소백산(1,439.7m). 1,400m가 넘는 산들입니다.",
    "hiking-destinations-breathtaking-ko": "1~3위 공룡능선(설악산 능선)·제주 올레길·네팔 히말라야 안나푸르나 코스. 능선과 트레킹 코스가 1~3위입니다.",
}

def build_question_page(snap, q):
    title = f"“{q['text']}” — GenRank.com 2026-52주 상위 3개 | 고도역전"
    desc = f"GenRank.com이 2026-52주에 AI 6곳에 실제로 물어본 질문 “{q['text']}”. 상위 3개는 {', '.join(q['top3'])}입니다. 공식 해발고도와 나란히 봅니다. 출처: GenRank.com"
    url = BASE_URL + f"q/{q['slug']}/"
    items = []
    for i, n in enumerate(q["top3"]):
        m = by_name(snap, n)
        if m:
            sub = (f"GenRank.com 산 및 등산로 {m['rank']}위 · 해발 {elev_text(m)} · 고도 {m['elevation_rank']}위" if m.get("is_mountain") else f"GenRank.com 산 및 등산로 {m['rank']}위 · 능선/트레킹 코스")
            nm = f'<a href="../../m/{m["slug"]}/">{e(n)}</a>'
        else:
            sub = ""; nm = e(n)
        items.append(f'<li><b style="color:var(--ai);font-variant-numeric:tabular-nums">{i+1}위</b> &nbsp;{nm} <span style="color:var(--muted);font-size:14px">— {sub}</span></li>')
    body = (f'<p class="crumb"><a href="../../">고도역전</a> / <a href="../../c/places-travel-mountains/">산 및 등산로</a> / 질문</p>'
            f'<h1>“{e(q["text"])}”</h1>'
            f'<p class="dek">GenRank.com이 2026-52주에 AI 6곳(ChatGPT·네이버 AI 브리핑·Claude·Gemini·구글 AI 개요·네이버 AI탭)에 실제로 물어본 질문입니다. 답변에 나온 브랜드를 세어 순위를 냈고, 답변에 나온 브랜드는 {q["brands"]}개입니다.</p>'
            f'<div class="kv"><div><small>질문 랭킹 점수</small><b>{q["score"]}</b><span>GenRank.com</span></div><div><small>답변에 나온 브랜드</small><b>{q["brands"]}개</b><span>2026-52주</span></div>'
            f'<div><small>측정 주</small><b>2026-52</b><span>2026-12-20 측정</span></div><div><small>방법론</small><b>v7.2</b><span>가중 합산</span></div></div>'
            f'<h2>이 질문의 상위 3개</h2><ul class="plain" style="font-size:19px;line-height:1.9">{"".join(items)}</ul>'
            f'<div class="insight"><p>{e(QUESTION_NOTES.get(q["slug"], ""))}</p><small>질문별 1~3위는 GenRank.com 2026-52주, 해발고도는 산림청 산정보·한국관광공사 기준입니다. GenRank.com 점수는 품질이나 판매 순위가 아닙니다.</small></div>'
            f'<h2>출처</h2><ul class="plain"><li><a href="{e(q["genrank_url"])}" target="_blank" rel="noopener">GenRank.com — 이 질문 페이지</a></li>'
            f'<li><a href="{CAT_URL}" target="_blank" rel="noopener">GenRank.com — 산 및 등산로 전체 순위</a></li></ul>'
            f'<a class="backlink" href="../../">고도역전 — 토글로 순위가 뒤집히는 순간 보기</a>')
    return page_shell(title, desc, url, BASE_URL + "assets/og.png", "../../", body)

# ------------------------------------------------------------------ fonts
def subset_fonts(corpus_text):
    fonts_dir = DIST / "assets" / "fonts"; fonts_dir.mkdir(parents=True, exist_ok=True)
    repo_fonts = ROOT / "fonts"; repo_fonts.mkdir(parents=True, exist_ok=True)
    chars = set(corpus_text)
    chars |= set(" 0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.,:;!?()[]{}<>+-–—·▲▼△▽%/&'\"~…“”‘’#@_=|")
    charset = "".join(sorted(c for c in chars if c >= " "))
    cf = ROOT / "data" / "charset.txt"; cf.write_text(charset, encoding="utf-8")
    from fontTools import subset
    for out_name, src in FONT_SRC.items():
        dst = fonts_dir / out_name
        if not Path(src).exists():
            # GitHub Actions 등 OTF/TTF 원본이 없는 곳: 저장소에 커밋해 둔 woff2 사본을 그대로 씀
            pre = repo_fonts / out_name
            if pre.exists():
                shutil.copyfile(pre, dst)
                print(f"  font {out_name}: {dst.stat().st_size/1024:.0f} KB (repo copy)")
            else:
                print("  [skip font] missing", src)
            continue
        args = [src, f"--text-file={cf}", f"--output-file={dst}", "--flavor=woff2", "--layout-features=*", "--no-hinting", "--desubroutinize", "--name-IDs=*", "--drop-tables+=DSIG"]
        subset.main(args)
        shutil.copyfile(dst, repo_fonts / out_name)  # 저장소 사본도 최신 서브셋으로
        print(f"  font {out_name}: {dst.stat().st_size/1024:.0f} KB")

def localize(text, snap):
    m = snap["meta"]
    wk = str(m.get("week_label") or "2026-52")
    ed = str(m.get("edition_date") or "2026-12-20")
    mv = str(m.get("methodology_version") or "7.2")
    mw = m.get("matrix_window") or {}
    if mw.get("from_week") and mw.get("to_week"):
        text = text.replace("2026-49~52", f"{mw['from_week']}~{str(mw['to_week'])[-2:]}")
    return text.replace("2026-52", wk).replace("2026-12-20", ed).replace("v7.2", "v" + mv)


def main():
    snap = json.loads(DATA.read_text(encoding="utf-8"))
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets").mkdir(parents=True)
    (DIST / "assets" / "styles.css").write_text((SRC / "styles.css").read_text(encoding="utf-8"), encoding="utf-8")
    (DIST / "assets" / "app.js").write_text((SRC / "app.js").read_text(encoding="utf-8"), encoding="utf-8")
    (DIST / "assets" / "snapshot.js").write_text("window.__GR_SNAPSHOT__=" + json.dumps(snap, ensure_ascii=False) + ";\n", encoding="utf-8")
    og_src = ROOT / "assets" / "og.png"   # 저장소에 커밋해 둔 1200×630 og 이미지 (scripts/make_og.py로 생성)
    if og_src.exists():
        shutil.copyfile(og_src, DIST / "assets" / "og.png")

    pages = {}
    pages["index.html"] = build_index(snap)
    for m in snap["mountains"]:
        d = DIST / "m" / m["slug"]; d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(build_mountain_page(snap, m), encoding="utf-8")
        pages[f'm/{m["slug"]}/'] = True
    d = DIST / "c" / "places-travel-mountains"; d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(build_category_mountains(snap), encoding="utf-8"); pages["c/places-travel-mountains/"] = True
    d = DIST / "c" / "places-travel-parks"; d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(build_category_parks(snap), encoding="utf-8"); pages["c/places-travel-parks/"] = True
    for q in snap["questions"]:
        d = DIST / "q" / q["slug"]; d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(build_question_page(snap, q), encoding="utf-8"); pages[f'q/{q["slug"]}/'] = True
    (DIST / "index.html").write_text(pages["index.html"], encoding="utf-8")

    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}sitemap.xml\n", encoding="utf-8")
    urls = [""] + [k for k in pages if k != "index.html"]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append(f"<url><loc>{BASE_URL}{u}</loc><lastmod>2026-12-26</lastmod><changefreq>weekly</changefreq></url>")
    sm.append("</urlset>")
    (DIST / "sitemap.xml").write_text("\n".join(sm), encoding="utf-8")
    (DIST / ".nojekyll").write_text("", encoding="utf-8")

    # 새 측정 주가 오면(매주 일요일 자동 갱신) 템플릿에 적힌 2026-52 / 2026-12-20 / v7.2 표기를 스냅샷 값으로 바꿔 줌
    for p in list(DIST.rglob("index.html")):
        p.write_text(localize(p.read_text(encoding="utf-8"), snap), encoding="utf-8")

    # corpus for font subsetting (all HTML + JS + CSS visible text)
    corpus = []
    for ext in ("index.html",):
        corpus.append((DIST / ext).read_text(encoding="utf-8"))
    for p in list(DIST.rglob("index.html")):
        corpus.append(p.read_text(encoding="utf-8"))
    corpus.append((DIST / "assets" / "app.js").read_text(encoding="utf-8"))
    corpus.append((DIST / "assets" / "snapshot.js").read_text(encoding="utf-8"))
    corpus.append((DIST / "assets" / "styles.css").read_text(encoding="utf-8"))
    text = re.sub(r"<[^>]+>", " ", "\n".join(corpus))
    text = html.unescape(text)
    if "--no-fonts" not in sys.argv:
        print("subsetting fonts…")
        subset_fonts(text)
    # GitHub Pages 'Deploy from a branch → main /docs'용 사본.
    # (Pickle GitHub App 토큰에는 workflows 권한이 없어 Actions 워크플로 파일을 푸시할 수 없어 브랜치 배포를 씁니다.)
    docs_dir = ROOT / "docs"
    if docs_dir.exists():
        shutil.rmtree(docs_dir)
    shutil.copytree(DIST, docs_dir)
    print(f"mirrored {docs_dir}")

    n_pages = len(list(DIST.rglob("index.html")))
    print(f"built {n_pages} html pages into {DIST}")
    print("BASE_URL:", BASE_URL)

if __name__ == "__main__":
    main()
