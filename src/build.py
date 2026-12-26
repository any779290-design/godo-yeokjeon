#!/usr/bin/env python3
"""고도역전 v2 — 정적 사이트 생성기 (SSG).

"등산 현실 검증기": 내 조건(왕초보·2시간컷 등)을 고르면
  AI 추천 1순위(GenRank.com)  vs  내 조건에 맞는 1순위(공식 해발고도로 거른 산)
가 고도 단면 위에서 1:1 로 뒤집히는 화면을 첫 HTML에 그대로 담습니다.

data/snapshot.json (GenRank.com API v2 · 2026-53주 · 2026-12-27 측정) + src/ 템플릿 →
dist/ (index.html, m/<slug>/, c/<key>/, q/<slug>/, robots.txt, sitemap.xml, assets/*)

실행:  python3 src/build.py [--no-fonts]
배포:  SITE_URL=https://any779290-design.github.io/godo-yeokjeon/ python3 src/build.py
       → dist/ 를 만든 뒤 GitHub Pages 가 서빙하는 docs/ 로 통째로 복사합니다.
"""
import json, os, sys, re, shutil, html, math, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
DATA = ROOT / "data" / "snapshot.json"
DIST = ROOT / "dist"
BASE_URL = os.environ.get("SITE_URL", "https://any779290-design.github.io/godo-yeokjeon/").rstrip("/") + "/"
CAT_URL = "https://www.genrank.com/ko-kr/c/places-travel-mountains"
PARKS_URL = "https://www.genrank.com/ko-kr/c/places-travel-parks"
WEATHER_URL = "https://www.weather.go.kr/w/weather/forecast/short-term.do"
KNPS_URL = "https://www.knps.or.kr/front/portal/visit/visitCourseMain.do"
FONT_SRC = {
    "Pretendard-Regular.woff2": "/workspace/work/fonts/Pretendard-Regular.otf",
    "Pretendard-Medium.woff2": "/workspace/work/fonts/Pretendard-Medium.otf",
    "Pretendard-SemiBold.woff2": "/workspace/work/fonts/Pretendard-SemiBold.otf",
    "Pretendard-Bold.woff2": "/workspace/work/fonts/Pretendard-Bold.otf",
    "Pretendard-ExtraBold.woff2": "/workspace/work/fonts/Pretendard-ExtraBold.otf",
    "NotoSerifCJKkr-Regular.woff2": "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf",
}
SURF_SHORT = {"chatgpt": "ChatGPT", "naver_briefing": "네이버 AI 브리핑", "claude": "Claude",
              "gemini": "Gemini", "google_aio": "구글 AI 개요", "naver_tab": "네이버 AI탭"}


def e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def num(v, d=1):
    return f"{float(v):,.{d}f}"


def elev_text(m):
    return re.sub(r"\.0$", "", num(m["elevation_m"], 1)) + " m"


def score_text(m):
    return f"{float(m['score']):.1f}"


def by_name(snap, name):
    for m in snap["mountains"]:
        if m["name"] == name:
            return m
    return None


def elevated(snap):
    return [m for m in snap["mountains"] if m.get("is_mountain")]


def ordered(snap):
    return sorted(snap["mountains"], key=lambda m: m["rank"])


def ai_first(snap):
    return ordered(snap)[0]


def meta_wk(snap):
    return str(snap["meta"].get("week_label") or "2026-53")


def meta_ed(snap):
    return str(snap["meta"].get("edition_date") or snap["meta"].get("week_start"))


def meta_wv(snap):
    return str(snap["meta"].get("methodology_version") or "7.3")


def matrix_window_text(snap):
    mw = snap["meta"].get("matrix_window") or {}
    if mw.get("from_week") and mw.get("to_week"):
        return f"{mw['from_week']}~{str(mw['to_week'])[-2:]}"
    return "최근 4주"


def last_checked_text(snap):
    rt = snap["meta"].get("api_fetched_at") or snap["meta"].get("retrieved_at") or ""
    return rt.replace("T", " ")[:16] + " KST" if rt else ""


def next_measure_text(snap):
    try:
        import datetime
        ws = datetime.date.fromisoformat(snap["meta"]["week_start"])
        nd = ws + datetime.timedelta(days=7)
        wd = "월화수목금토일"[nd.weekday()]
        return f"{nd.isoformat()}({wd})"
    except Exception:
        return "다음 일요일"


# ---------------------------------------------------------------- derived numbers
def est_minutes(m):
    """해발고도만으로 계산한 거친 왕복 추정: 해발 100 m당 오르기 12분 + 내리기 8분 + 휴식 20분."""
    return int(round((float(m["elevation_m"]) * 0.2 + 20) / 5.0) * 5)


def fmt_min(mins):
    h, mm = divmod(int(mins), 60)
    if h and mm:
        return f"약 {h}시간 {mm}분"
    if h:
        return f"약 {h}시간"
    return f"약 {mm}분"


def level_of(m):
    x = float(m["elevation_m"])
    if x < 400:
        return ("1", "여유 · 왕초보")
    if x < 800:
        return ("2", "보통 · 반나절")
    if x < 1200:
        return ("3", "힘듦 · 하루")
    return ("4", "산악 · 긴 하루")


def consensus(m):
    c = m.get("mentions_4w") or {}
    tot = sum(c.values())
    if not tot:
        return None
    top_id = max(c, key=lambda k: c[k])
    return {"total": tot, "nz": sum(1 for v in c.values() if v > 0), "top_id": top_id,
            "top_v": c[top_id], "share": int(round(c[top_id] / tot * 100))}


def max_elev_scale(snap):
    mx = max(float(m["elevation_m"]) for m in elevated(snap))
    return int(math.ceil(mx / 500.0) * 500)


def surf_name(snap, sid):
    for s in snap["meta"]["surfaces"]:
        if s["id"] == sid:
            return s["name"]
    return sid


def checklist_items(m):
    """해발고도·계절에 맞춘 준비물 (사이트 기준의 일반 목록, 공식 규정 아님)."""
    x = float(m["elevation_m"])
    items = []
    if x >= 1000:
        items.append(("water", "물 1 L 이상"))
    else:
        items.append(("water", "물 500 ml 이상"))
    items.append(("food", "간식 (에너지바·김밥 등)"))
    items.append(("shoes", "바닥이 닿는 신발 (운동화·등산화)"))
    items.append(("power", "보조배터리 (지도·조명 겸용)"))
    if x >= 800:
        items.append(("jacket", "방풍·보온 겉옷"))
    if x >= 1000:
        items.append(("light", "손전등 또는 헤드랜턴"))
    items.append(("winter_ice", "아이젠 (겨울 눈·얼음 대비)"))
    items.append(("winter_glove", "장갑·모자"))
    return items


def cta_links(m):
    q = urllib.parse.quote(m["name"] + " 등산로")
    return [
        ("map", f"https://map.naver.com/p/search/{q}", "네이버지도에서 들머리·등산로 찾기", "지도"),
        ("map", f"https://www.google.com/maps/search/?api=1&query={q}", "구글 지도에서 보기", "지도"),
        ("weather", WEATHER_URL, "기상청 단기예보로 산행 날씨 확인", "기상청"),
        ("knps", KNPS_URL, "국립공원공단 산행 코스 안내", "공립공원"),
    ]


# ---------------------------------------------------------------- conditions (현실 검증기)
def find_question(snap, slug):
    for q in snap["questions"]:
        if q["slug"] == slug:
            return q
    return None


def condition_presets(snap):
    """조건 칩 6개. 모든 규칙은 화면에 그대로 적고, 공식 수치(해발고도·GenRank 순위·질문 1~3위)만 씁니다."""
    el = elevated(snap)

    def pick_by_rank(ms):
        ms = [m for m in ms if m]
        return sorted(ms, key=lambda m: m["rank"])[0] if ms else None

    presets = []

    # 1
    ms = [m for m in el if m["elevation_m"] <= 350]
    presets.append({"id": "beginner", "chip": "왕초보 · 2시간컷", "sub": "해발 350 m 이하",
                    "rule": "해발 350 m 이하인 산 중 GenRank.com 순위가 가장 높은 산",
                    "rule_short": "해발 350 m 이하", "cands": [m["name"] for m in sorted(ms, key=lambda x: x["rank"])],
                    "pick": pick_by_rank(ms)["name"] if ms else ""})
    # 2
    low = sorted(el, key=lambda m: m["elevation_m"])
    presets.append({"id": "knee", "chip": "무릎 보호 · 가장 낮은 산", "sub": "해발 최저",
                    "rule": "해발고도가 가장 낮은 산 (오르내림이 가장 적다고 보고 고도만으로 고름)",
                    "rule_short": "해발 최저 1곳", "cands": [low[0]["name"]] if low else [],
                    "pick": low[0]["name"] if low else ""})
    # 3
    qw = find_question(snap, "travel-mountains-best-general-2")
    snow = []
    if qw:
        for n in qw["top3"]:
            m = by_name(snap, n)
            if m and m.get("is_mountain"):
                snow.append(m)
    presets.append({"id": "snow", "chip": "겨울 눈꽃 설산", "sub": "‘겨울 눈꽃’ 질문 1~3위",
                    "rule": "GenRank.com 질문 ‘겨울 눈꽃 산행하기 좋은 산 어디야?’ 1~3위 중 GenRank.com 종합 순위가 가장 높은 산",
                    "rule_short": "‘겨울 눈꽃’ 질문 1~3위",
                    "cands": [m["name"] for m in sorted(snow, key=lambda x: x["rank"])],
                    "pick": pick_by_rank(snow)["name"] if snow else ""})
    # 4
    ms = [m for m in el if 500 <= m["elevation_m"] < 1000]
    presets.append({"id": "middling", "chip": "반나절 중급", "sub": "해발 500~1,000 m",
                    "rule": "해발 500 m 이상 1,000 m 미만인 산 중 GenRank.com 순위가 가장 높은 산",
                    "rule_short": "해발 500~1,000 m",
                    "cands": [m["name"] for m in sorted(ms, key=lambda x: x["rank"])],
                    "pick": pick_by_rank(ms)["name"] if ms else ""})
    # 5
    hi = sorted(el, key=lambda m: -m["elevation_m"])
    presets.append({"id": "highest", "chip": "최고 고도 도전", "sub": "해발 최고",
                    "rule": "해발고도가 가장 높은 산",
                    "rule_short": "해발 최고 1곳", "cands": [hi[0]["name"]] if hi else [],
                    "pick": hi[0]["name"] if hi else ""})
    # 6
    ms = [m for m in el if m["elevation_m"] >= 1000]
    presets.append({"id": "peak", "chip": "정상 인증샷 · 1,000 m+", "sub": "해발 1,000 m 이상",
                    "rule": "해발 1,000 m 이상인 산 중 GenRank.com 순위가 가장 높은 산",
                    "rule_short": "해발 1,000 m 이상",
                    "cands": [m["name"] for m in sorted(ms, key=lambda x: x["rank"])],
                    "pick": pick_by_rank(ms)["name"] if ms else ""})
    top = ai_first(snap)
    for p in presets:
        p["ai"] = top["name"]
        p["match"] = p["pick"] == top["name"]
    return presets


def cond_by_id(presets, cid):
    for p in presets:
        if p["id"] == cid:
            return p
    return presets[0]


# ---------------------------------------------------------------- index fragments
def ridge_html(snap):
    ms = sorted(elevated(snap), key=lambda m: m["rank"])
    maxs = max(m["score"] for m in ms)
    out = []
    for i, m in enumerate(ms):
        h = max(8, round(m["score"] / maxs * 216))
        sel = " sel" if m["name"] == ai_first(snap)["name"] else ""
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
        out.append(
            f'<li class="row" tabindex="0" role="button" data-name="{e(m["name"])}">'
            f'<span class="rk tnum">{i+1:02d}</span>'
            f'<div class="nm-wrap"><div class="nm">{e(m["name"])}</div><div class="sub">{sub}</div></div>'
            f'<svg class="spark" viewBox="0 0 150 38" aria-hidden="true"><line x1="0" y1="37.5" x2="150" y2="37.5" stroke="rgba(241,237,226,.18)"/><path class="bar" style="transform:scaleY({h/100:.3f})" d="M6 38 L75 3 L144 38 Z"/></svg>'
            f'<div class="val"><b class="tnum">{score_text(m)}</b><small>GenRank 점수</small></div>'
            f'<div class="{dcls}"><b class="tnum">{dtxt}</b><em>고도순 {m["elevation_rank"]}위</em></div>'
            f'<a class="gr" href="{e(m["genrank_url"])}" target="_blank" rel="noopener" aria-label="GenRank.com에서 {e(m["name"])} 보기">GenRank ↗</a>'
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


def checklist_html_static(m):
    items = checklist_items(m)
    lis = "".join(
        f'<li><label><input type="checkbox" data-ck="{k}"><span>{e(t)}</span></label></li>' for k, t in items)
    return f'<ul class="ck" data-mountain="{e(m["name"])}">{lis}</ul>'


def cta_html(m):
    links = "".join(
        f'<a class="cta" href="{e(u)}" target="_blank" rel="noopener"><b>{e(t)}</b><span>{e(s)}</span></a>'
        for _, u, t, s in cta_links(m))
    return (f'<div class="cta-grid">{links}'
            f'<a class="cta" href="{e(m["genrank_url"])}" target="_blank" rel="noopener"><b>GenRank.com에서 {e(m["name"])} 보기</b><span>GenRank</span></a>'
            f'<a class="cta" href="{e(m["elevation_source_url"])}" target="_blank" rel="noopener"><b>해발고도 출처 보기</b><span>공공데이터</span></a></div>')


def detail_html(snap, m):
    if not m:
        return ""
    gain = m["elevation_gain"] if m.get("is_mountain") else None
    if m.get("is_mountain"):
        prev = m.get("previous_rank")
        prevtxt = (f'지난주 {prev}위 → 이번 주 {m["rank"]}위' if prev and prev != m["rank"] else
                   (f'지난주와 같은 {m["rank"]}위' if prev else '순위 14위 이하(주간 변동 자료 없음)'))
        elevblock = (f'<div class="duo"><div class="ai"><small>AI 순위</small><b>{m["rank"]}위</b>'
                     f'<span>{score_text(m)}점 · {prevtxt}</span></div>'
                     f'<div class="elev"><small>고도 순위</small><b>{m["elevation_rank"]}위</b><span>해발 {elev_text(m)}' + (f' · {e(m["peak"])}' if m.get("peak") else '') + '</span></div></div>')
    else:
        elevblock = (f'<div class="duo"><div class="ai"><small>AI 순위</small><b>{m["rank"]}위</b><span>{score_text(m)}점</span></div>'
                     f'<div class="elev"><small>해발고도</small><b style="font-size:22px">미확인</b><span>능선·둘레길·해외 트레킹</span></div></div>')
    gainline = ""
    if m.get("is_mountain") and gain:
        col = "var(--elev)" if gain > 0 else "var(--ai)"
        txt = f"고도로 세우면 ▲{gain}" if gain > 0 else f"고도로 세우면 ▼{-gain}"
        gainline = f'<p class="origin" style="margin:0 0 6px;color:var(--muted)"><b style="color:{col}">{txt}</b> (고도 데이터가 있는 {len(elevated(snap))}개 산 기준)</p>'
    if m.get("mentions_4w"):
        lis = []
        for s in snap["meta"]["surfaces"]:
            c = m["mentions_4w"][s["id"]]
            lis.append(f'<li><span>{e(s["name"])} <span class="w">{round(s["weight"]*100)}%</span></span><span class="tr"><i style="width:{min(100, c/20*100):.0f}%"></i></span><b class="tnum">{c}/20</b></li>')
        co = consensus(m)
        ment = (f'<h4>AI 6곳이 이 산을 부른 답변 수 <span style="text-transform:none;letter-spacing:0">(최근 4주 {matrix_window_text(snap)} · AI마다 답변 20개 중)</span></h4><ul class="ment">'
                + "".join(lis) + '</ul>'
                + (f'<p class="sec-note">AI 6곳 중 <b style="color:var(--paper)">{co["nz"]}곳</b>이 언급 · 가장 많이 부른 곳 <b style="color:var(--paper)">{e(surf_name(snap, co["top_id"]))}</b> {co["top_v"]}회({co["share"]}%)</p>' if co else ""))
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
    cta = ""
    if m.get("is_mountain"):
        lv, lvt = level_of(m)
        cta = (f'<div class="next" id="nextSteps">'
               f'<h4>이 산, 다음에 할 일 <span style="text-transform:none;letter-spacing:0">(추정 · 공식 확인 링크)</span></h4>'
               f'<p class="est"><b>{fmt_min(est_minutes(m))}</b> 왕복 추정 · 난이도 <b>Lv.{lv} {e(lvt)}</b></p>'
               f'<p class="sec-note">해발 100 m당 오르기 12분 + 내리기 8분 + 휴식 20분으로 계산한 거친 추정입니다. 등산로 길이·경사는 반영하지 않았으니 실제 코스 시간은 지도·공식 안내를 확인하세요.</p>'
               f'{cta_html(m)}'
               f'<h4>준비물 체크리스트 <span style="text-transform:none;letter-spacing:0">(체크는 이 브라우저에 저장)</span></h4>'
               f'<p class="ck-count" data-ckcount>{e(m["name"])} 준비 0/{len(checklist_items(m))}</p>'
               f'{checklist_html_static(m)}'
               f'<button type="button" class="bookmark" data-bookmark="{e(m["name"])}" aria-pressed="false">☆ 관심 산 보관함에 담기</button>'
               f'</div>')
    return (f'<p class="k">선택한 산</p><h3>{e(m["name"])}</h3>'
            f'<p class="peak">' + (f'{e(m["peak"])} · ' if m.get("peak") else '') + f'GenRank.com 산 및 등산로 {m["rank"]}위</p>'
            + elevblock + gainline +
            f'<h4>9주 순위 추이</h4>{history_svg(m)}{ment}{com}'
            f'{cta}'
            f'<h4>GenRank.com에서 보기</h4><ul class="links">{links}</ul>{origin}')


def profile_svg(snap, ai, pick):
    """AI 1순위와 내 조건 1순위를 같은 눈금(해발 m)의 고도 단면으로 1:1 비교."""
    maxE = max_elev_scale(snap)
    W, H = 760, 260
    base, top = 228, 34

    def hh(m):
        return max(6.0, float(m["elevation_m"]) / maxE * (base - top))

    def tri(cx, h, cls):
        return f'<polygon class="{cls}" points="{cx-150:.0f},{base} {cx:.0f},{base-h:.1f} {cx+150:.0f},{base}"></polygon>'

    grid = []
    g = 500
    while g <= maxE:
        y = base - g / maxE * (base - top)
        grid.append(f'<line class="gl" x1="24" y1="{y:.1f}" x2="{W-24}" y2="{y:.1f}"></line>'
                    f'<text class="gx" x="28" y="{y-4:.1f}">{g:,} m</text>')
        g += 500
    ai_h, pk_h = hh(ai), hh(pick)
    ai_y, pk_y = base - ai_h, base - pk_h
    return (f'<svg class="profile" viewBox="0 0 {W} {H}" role="img" aria-label="고도 단면 비교: {e(ai["name"])} {num(ai["elevation_m"],1)} m 대 {e(pick["name"])} {num(pick["elevation_m"],1)} m">'
            + "".join(grid) +
            f'<line class="base" x1="24" y1="{base}" x2="{W-24}" y2="{base}"></line>'
            + tri(190, ai_h, "tri-ai") + tri(570, pk_h, "tri-me") +
            f'<text class="pk-n" x="190" y="{ai_y-26:.1f}" text-anchor="middle">{e(ai["name"])}</text>'
            f'<text class="pk-e ai" x="190" y="{ai_y-6:.1f}" text-anchor="middle">{num(ai["elevation_m"],1)} m · AI {ai["rank"]}위</text>'
            f'<text class="pk-n" x="570" y="{pk_y-26:.1f}" text-anchor="middle">{e(pick["name"])}</text>'
            f'<text class="pk-e me" x="570" y="{pk_y-6:.1f}" text-anchor="middle">{num(pick["elevation_m"],1)} m · AI {pick["rank"]}위</text>'
            f'<text class="axis" x="{W/2:.0f}" y="{H-8}" text-anchor="middle">같은 눈금 · 0 ~ {maxE:,} m</text>'
            f'</svg>')


def vs_html(snap, presets, cid=None):
    p = cond_by_id(presets, cid) if cid else presets[0]
    ai = by_name(snap, p["ai"])
    pick = by_name(snap, p["pick"])
    if not pick:
        return (f'<div class="vs" data-cond="{e(p["id"])}"><div class="vs-empty">'
                f'<p>조건에 맞는 산이 없습니다.</p><button type="button" data-reset-cond>조건 초기화</button></div></div>')
    cands = [by_name(snap, n) for n in p["cands"] if by_name(snap, n)]
    cand_rows = "".join(
        f'<li class="cand{" sel" if m["name"] == pick["name"] else ""}">'
        f'<a href="#board" data-jump="{e(m["name"])}">'
        f'<span class="ci tnum">{i+1}</span><b>{e(m["name"])}</b>'
        f'<span class="ce tnum">해발 {elev_text(m)}</span>'
        f'<span class="cr tnum">AI {m["rank"]}위</span>'
        f'<span class="ct tnum">{fmt_min(est_minutes(m))}</span></a></li>'
        for i, m in enumerate(cands))
    verdict = (f'AI가 맞혔습니다 — 이 조건에서도 AI 1순위 <b>{e(ai["name"])}</b>이(가) 1순위입니다.'
               if p["match"] else
               f'뒤집힘 — AI 1순위 <b>{e(ai["name"])}</b>({num(ai["elevation_m"],1)} m)을(를) 밀어내고, 조건에 맞는 {len(cands)}곳 중 <b>{e(pick["name"])}</b>이(가) 1순위로 올라옵니다.')
    cta = (f'<a class="cta sm" href="{e(cta_links(pick)[0][1])}" target="_blank" rel="noopener"><b>네이버지도</b><span>들머리 찾기</span></a>'
           f'<a class="cta sm" href="{e(cta_links(pick)[1][1])}" target="_blank" rel="noopener"><b>구글 지도</b><span>들머리 찾기</span></a>'
           f'<a class="cta sm" href="{WEATHER_URL}" target="_blank" rel="noopener"><b>기상청</b><span>산행 날씨</span></a>'
           f'<a class="cta sm" href="{e(pick["genrank_url"])}" target="_blank" rel="noopener"><b>GenRank.com</b><span>{e(pick["name"])} 페이지</span></a>')
    return (f'<div class="vs" data-cond="{e(p["id"])}">'
            f'<div class="vs-head"><p class="vs-rule"><span class="lab">내 조건</span> <b>{e(p["chip"])}</b> — {e(p["rule"])}</p>'
            f'<p class="vs-count">조건에 맞는 산 <b>{len(cands)}곳</b> · {e(meta_wk(snap))}주</p></div>'
            f'<div class="vs-grid">'
            f'<article class="vs-card ai"><p class="vs-k">AI 추천 1순위 · GenRank.com 산 및 등산로 {ai["rank"]}위</p>'
            f'<h3>{e(ai["name"])}</h3><p class="vs-elev tnum">{num(ai["elevation_m"],1)} m' + (f' · {e(ai["peak"])}' if ai.get("peak") else '') + '</p>'
            f'<p class="vs-line"><span>GenRank 점수</span><b class="tnum">{score_text(ai)}</b></p>'
            f'<p class="vs-line"><span>고도 순위</span><b class="tnum">{len(elevated(snap))}곳 중 {ai["elevation_rank"]}위</b></p>'
            f'<p class="vs-line"><span>예상 왕복</span><b>{fmt_min(est_minutes(ai))}</b></p>'
            f'<a class="gr-link" href="{e(ai["genrank_url"])}" target="_blank" rel="noopener">GenRank.com에서 {e(ai["name"])} 보기 ↗</a></article>'
            f'<div class="vs-mid"><span>VS</span><em>{"일치" if p["match"] else "뒤집힘"}</em></div>'
            f'<article class="vs-card me"><p class="vs-k">내 조건 1순위 · 공식 해발고도로 거른 결과</p>'
            f'<h3>{e(pick["name"])}</h3><p class="vs-elev tnum">{num(pick["elevation_m"],1)} m' + (f' · {e(pick["peak"])}' if pick.get("peak") else '') + '</p>'
            f'<p class="vs-line"><span>GenRank 순위</span><b class="tnum">{pick["rank"]}위 · {score_text(pick)}점</b></p>'
            f'<p class="vs-line"><span>고도 순위</span><b class="tnum">{len(elevated(snap))}곳 중 {pick["elevation_rank"]}위</b></p>'
            f'<p class="vs-line"><span>예상 왕복</span><b>{fmt_min(est_minutes(pick))} <small>(추정)</small></b></p>'
            f'<a class="gr-link" href="{e(pick["genrank_url"])}" target="_blank" rel="noopener">GenRank.com에서 {e(pick["name"])} 보기 ↗</a></article>'
            f'</div>'
            f'{profile_svg(snap, ai, pick)}'
            f'<p class="vs-verdict">{verdict}</p>'
            f'<div class="vs-cta">{cta}</div>'
            f'<details class="cand-box"><summary>조건에 맞는 {len(cands)}곳 전체 보기</summary><ol class="cands">{cand_rows}</ol></details>'
            f'</div>')


def findings_html(snap, presets):
    """의외의 발견 3장 — 첫 HTML에 수치·근거·해석 라벨을 그대로."""
    cards = []
    # 1: 초보자 질문 1~3위
    q = find_question(snap, "mountain-trails-beginners-ko")
    if q and len(q["top3"]) >= 3:
        ms = [by_name(snap, n) for n in q["top3"]]
        if all(ms) and all(m.get("is_mountain") for m in ms):
            el = "/".join(elev_text(m) for m in ms)
            lim = max(m["elevation_m"] for m in ms)
            upto = int(math.ceil(lim / 10.0) * 10)
            cards.append(
                f'<article class="find"><p class="fk"><span class="num">01</span> 초보자에게 물었더니</p>'
                f'<h3>“초보자에게 가장 좋은 등산 코스는?” 1~3위 셋 다 해발 {upto:,} m 미만</h3>'
                f'<p class="fbody"><b>{e(ms[0]["name"])}</b> {elev_text(ms[0])} · <b>{e(ms[1]["name"])}</b> {elev_text(ms[1])} · <b>{e(ms[2]["name"])}</b> {elev_text(ms[2])}. '
                f'AI 6곳이 초보자에게 권한 산은 전부 낮은 산입니다.</p>'
                f'<p class="flabel">확인한 사실 · 출처: GenRank.com 질문 페이지({e(meta_wk(snap))}주) + 산림청·서울시 해발고도</p>'
                f'<a class="find-link" href="{e(q["genrank_url"])}" target="_blank" rel="noopener">GenRank.com 질문 페이지 ↗</a></article>')
    # 2: 국립공원 1위 vs 설악산
    if len(snap["parks"]) >= 2:
        p1, p2 = snap["parks"][0], snap["parks"][1]
        cards.append(
            f'<article class="find"><p class="fk"><span class="num">02</span> 국립공원을 물으면</p>'
            f'<h3>대한민국 1위는 2위 — 1위 {e(p1["name"])}({float(p1["score"]):.1f}) &gt; 2위 {e(p2["name"])}({float(p2["score"]):.1f})</h3>'
            f'<p class="fbody">같은 AI 6곳에 ‘국립공원’을 물으면 1위는 미국 옐로스톤, 설악산 국립공원은 2위, 지리산은 3위입니다. '
            f'‘산 및 등산로’ 1위 설악산({score_text(ai_first(snap))}점)과는 다른 순위입니다.</p>'
            f'<p class="flabel">확인한 사실 · 출처: GenRank.com 국립공원 {e(meta_wk(snap))}주</p>'
            f'<a class="find-link" href="{e(p1["genrank_url"])}" target="_blank" rel="noopener">GenRank.com {e(p1["name"])} ↗</a> '
            f'<a class="find-link" href="{PARKS_URL}" target="_blank" rel="noopener">국립공원 순위 ↗</a></article>')
    # 3: AI 6곳 의견 갈림
    rows = [m for m in snap["mountains"] if m.get("mentions_4w")]
    if rows:
        cons = [(m, consensus(m)) for m in rows]
        top10 = [x for x in cons if x[0]["rank"] <= 10]
        maxshare = max(top10, key=lambda x: x[1]["share"])
        minshare = min(top10, key=lambda x: x[1]["share"])
        mm, mc = maxshare
        nm, nc = minshare
        cards.append(
            f'<article class="find"><p class="fk"><span class="num">03</span> AI 6곳도 서로 다릅니다</p>'
            f'<h3>{e(mm["name"])} 언급 {mc["total"]}회 중 {mc["top_v"]}회({mc["share"]}%)가 {e(surf_name(snap, mc["top_id"]))} 한 곳</h3>'
            f'<p class="fbody">상위 10위 가운데 한 AI 쏠림이 가장 큰 산은 {e(mm["name"])}, 가장 고른 산은 {e(nm["name"])}입니다 '
            f'({nc["total"]}회 중 최대 {nc["top_v"]}회 · {nc["share"]}%, AI {nc["nz"]}곳이 언급).</p>'
            f'<p class="flabel">확인한 사실 · GenRank.com 최근 4주({e(matrix_window_text(snap))}) AI별 언급 답변 수(답변 20개 중) · '
            f'<span class="interp">해석(데이터에 적힌 이유 아님)</span>: 한 AI에 쏠린 산은 그 AI 답변 방식이 바뀌면 순위가 크게 흔들릴 수 있습니다.</p>'
            f'<a class="find-link" href="{e(mm["genrank_url"])}" target="_blank" rel="noopener">GenRank.com {e(mm["name"])} ↗</a> '
            f'<a class="find-link" href="#matrix">AI 6곳 표 보기</a></article>')
    return "".join(cards)


def weekly_html(snap):
    """이번 주(새 측정) 순위 변동 — 다시 찾아올 이유이자 새 데이터."""
    def mv(m):
        pr = m.get("previous_rank")
        return (pr - m["rank"]) if pr else 0

    top10 = [m for m in snap["mountains"] if m["rank"] <= 10 and m.get("previous_rank") and m["previous_rank"] != m["rank"]]
    movers = sorted([m for m in snap["mountains"] if m.get("previous_rank") and abs(mv(m)) >= 4], key=lambda m: -abs(mv(m)))[:6]

    def row(m):
        d = mv(m)
        cls = "up" if d > 0 else "down"
        arrow = ("▲" + str(d)) if d > 0 else ("▼" + str(-d))
        return (f'<li><b>{e(m["name"])}</b> <span class="tnum">{m["previous_rank"]}위 → {m["rank"]}위</span> '
                f'<em class="tnum {cls}">{arrow}</em></li>')

    return (f'<div class="weekly"><div><h3>1~10위 중 바뀐 곳</h3><ul class="mv">{"".join(row(m) for m in top10) or "<li>변동 없음</li>"}</ul></div>'
            f'<div><h3>50위 안에서 크게 움직인 곳</h3><ul class="mv">{"".join(row(m) for m in movers)}</ul></div></div>')


def matrix_html(snap):
    rows = [m for m in elevated(snap) if m.get("mentions_4w")]
    surfs = snap["meta"]["surfaces"]
    maxc = max(m["mentions_4w"][s["id"]] for m in rows for s in surfs) or 1
    head = (f'<tr><th style="cursor:default"><button type="button" tabindex="-1" style="cursor:default">산 <b>{e(meta_wk(snap))} 순위</b></button></th>' +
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
            f'<p class="sec-note">숫자는 최근 4주({e(matrix_window_text(snap))}) 동안 그 AI가 답변 20개 가운데 이 산을 언급한 답변 수입니다. 열 머리글을 누르면 그 AI가 부른 순서로 위 목록이 바뀝니다. <a href="{CAT_URL}" target="_blank" rel="noopener">GenRank.com 산 및 등산로</a> · 출처: GenRank.com</p>')


def questions_html(snap):
    out = []
    for q in snap["questions"]:
        t3 = []
        for i, n in enumerate(q["top3"]):
            m = by_name(snap, n)
            if m and m.get("is_mountain"):
                t3.append(f'<li><b>{i+1}</b><a href="#board" data-jump="{e(n)}">{e(n)}</a> <span style="color:var(--faint);font-size:12px">{elev_text(m)}</span></li>')
            elif m:
                t3.append(f'<li><b>{i+1}</b><a href="#board" data-jump="{e(n)}">{e(n)}</a> <span style="color:var(--faint);font-size:12px">해발 미확인</span></li>')
            else:
                t3.append(f'<li><b>{i+1}</b><span>{e(n)}</span></li>')
        out.append(f'<li><a class="q" href="{e(q["genrank_url"])}" target="_blank" rel="noopener">{e(q["text"])}</a>'
                   f'<div class="meta">질문 랭킹 점수 {q["score"]} · 답변에 나온 브랜드 {q["brands"]}개 · {e(meta_wk(snap))}주 · '
                   f'<a href="{e(q["genrank_url"])}" target="_blank" rel="noopener">GenRank.com 질문 페이지 ↗</a></div><ol>{"".join(t3)}</ol></li>')
    return "".join(out)


PARKS_FLAG = {"옐로스톤 국립공원": "미국", "설악산 국립공원": "대한민국 · 2위", "지리산": "대한민국",
              "밴프 국립공원": "캐나다", "세렝게티 국립공원": "탄자니아"}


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
            f'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
            f'<meta property="og:locale" content="ko_KR">'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}">'
            f'<meta name="twitter:description" content="{e(desc)}"><meta name="twitter:image" content="{e(og_image)}">'
            f'{extra}')


FAVICON = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' fill='%230c0f0e'/%3E%3Cpath d='M8 52 L26 20 L36 36 L44 24 L56 52 Z' fill='%23a8d96a'/%3E%3C/svg%3E"


def jsonld(obj):
    return f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'


def og_for(rel):
    """저장소 assets/og 에 페이지별 og 이미지가 있으면 그 주소, 없으면 기본 og.png."""
    if (ROOT / "assets" / "og" / rel).exists():
        return BASE_URL + "assets/og/" + rel
    return BASE_URL + "assets/og.png"


# ------------------------------------------------------------------ index page
def build_index(snap):
    meta = snap["meta"]
    presets = condition_presets(snap)
    p0 = presets[0]
    ai = ai_first(snap)
    pick = by_name(snap, p0["pick"])
    el_count = len(elevated(snap))
    wk, ed, wv = meta_wk(snap), meta_ed(snap), meta_wv(snap)
    title = (f"고도역전 — AI 추천 1순위 vs 내 조건 1순위, 해발고도로 뒤집는 등산 현실 검증기 | GenRank.com {wk}주")
    desc = (f"AI 6곳은 {ai['name']}({elev_text(ai)})을(를) 1순위로 뽑았지만, ‘왕초보 2시간컷’ 조건을 넣으면 "
            f"{pick['name']}({elev_text(pick)})이(가) 1순위로 뒤집힙니다. GenRank.com 산 및 등산로 {wk}주({ed} 측정) 순위를 "
            f"공식 해발고도로 검증하고, 지도·날씨 확인과 준비물 체크리스트까지. 출처: GenRank.com")
    canon = BASE_URL
    og = BASE_URL + "assets/og.png"
    ld1 = {"@context": "https://schema.org", "@type": "WebApplication", "name": "고도역전 — 등산 현실 검증기",
           "url": canon, "description": desc, "applicationCategory": "TravelApplication",
           "operatingSystem": "웹 브라우저", "inLanguage": "ko", "isAccessibleForFree": True,
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
           "citation": ["https://www.genrank.com/ko-kr/c/places-travel-mountains"]}
    ld2 = {"@context": "https://schema.org", "@type": "ItemList",
           "name": f"GenRank.com 산 및 등산로 {wk}주 AI 추천 상위 5",
           "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": m["name"],
                                "url": BASE_URL + f"m/{m['slug']}/"} for i, m in enumerate([m for m in ordered(snap) if m.get("is_mountain")][:5])]}
    ais = '<button type="button" data-ai="" aria-pressed="true">전체 6곳</button>' + "".join(
        f'<button type="button" data-ai="{s["id"]}" aria-pressed="false">{e(s["name"])}</button>' for s in meta["surfaces"])
    chips = "".join(
        f'<button type="button" class="cond-chip" data-cond="{p["id"]}" aria-pressed="{"true" if p["id"] == p0["id"] else "false"}">'
        f'<b>{e(p["chip"])}</b><span>{e(p["sub"])}</span></button>' for p in presets)
    names = "".join(f'<option value="{e(m["name"])}"></option>' for m in snap["mountains"])
    sel = by_name(snap, p0["pick"])
    status_line = (f'<span class="n src">출처: GenRank.com</span>'
                   f'<span class="n">산 및 등산로 · {e(wk)}주({e(ed)} 측정) · 방법론 v{e(wv)}</span>'
                   f'<span>마지막 확인 {e(last_checked_text(snap))}</span>'
                   f'<span>다음 측정 {e(next_measure_text(snap))}</span>'
                   f'<span id="liveSlot">새 측정은 매주 일요일 13:00 KST 자동 갱신</span>')
    body = f'''<!doctype html>
<html lang="ko">
<head>{head_common(title, desc, canon, og, f'<link rel="icon" href="{FAVICON}"><meta name="theme-color" content="#0c0f0e">{jsonld(ld1)}{jsonld(ld2)}<link rel="stylesheet" href="assets/styles.css">')}
</head>
<body>
<a class="skip" href="#verify">본문으로</a>
<header class="top"><div class="wrap">
<a class="brand" href="./"><b>고도역전</b><span>Godo Yeokjeon</span></a>
<nav><a href="#verify">조건 검증기</a><a href="#board">전체 순위</a><a href="#matrix">AI 6곳 표</a><a href="#questions">질문 5개</a><a href="#locker">보관함</a><a href="#states">상태 안내</a></nav>
<span class="src-chip" id="srcChip"><i></i>GenRank API v2 · {e(wk)}주</span>
</div></header>
<main>
<div class="wrap"><div id="stateArea" class="state-area" aria-live="polite">
<div id="stateError" class="banner err" role="alert" hidden>
<div><b>요청 실패 — GenRank API에 연결하지 못했습니다.</b><span id="stateErrorMsg">저장된 스냅샷({e(wk)}주 · {e(ed)} 측정)으로 계속 보여 드립니다.</span></div>
<button type="button" id="retryBtn">다시 시도</button>
</div>
<div id="stateSlow" class="banner slow" role="status" hidden>
<div><b>응답이 평소보다 느립니다 (2.5초 초과).</b><span>기다리는 동안 저장된 스냅샷({e(wk)}주 · {e(ed)} 측정)을 먼저 보여 드립니다.</span></div>
<button type="button" id="slowSkipBtn">스냅샷으로 계속</button>
</div>
</div></div>

<section class="hero" id="verify"><div class="wrap">
<p class="eyebrow"><span style="color:var(--paper)">출처: GenRank.com</span> · 산 및 등산로 · <b>{e(wk)}주</b> · {e(ed)} 측정 · 방법론 v{e(wv)}</p>
<h1>AI가 1순위로 미는 <span class="fall">{e(ai["name"])}</span>({num(ai["elevation_m"],0)} m),<br>내 조건으로 세우면 <span class="leaf">{e(pick["name"])}</span>({num(pick["elevation_m"],0)} m).</h1>
<p class="lead">AI 6곳이 매주 같은 질문 5개에 답해 만든 산 순위(GenRank.com)는 <strong>{e(ai["name"])} 1위</strong>. 그런데 <strong>산림청·한국관광공사 공식 해발고도</strong>로 내 조건(체력·시간·계절)을 대 보면 1순위가 <strong>{e(pick["name"])}로 뒤집힙니다</strong>. 조건 칩 하나를 누르면 두 산이 고도 단면 위에서 1:1로 맞붙습니다.</p>

<div class="cond" role="group" aria-label="내 등산 조건 고르기">
<span class="lab">내 조건 고르기</span>
<div class="cond-chips" id="condChips">{chips}</div>
</div>

<div class="vs-wrap" id="vsBox">{vs_html(snap, presets, p0["id"])}</div>
<div class="vs-skeleton" id="vsSkeleton" hidden aria-label="불러오는 중">
<div class="sk sk-line w40"></div><div class="sk sk-block"></div><div class="sk sk-line w70"></div>
<p class="sk-note">GenRank API 응답을 기다리는 중입니다… 저장된 스냅샷({e(wk)}주 · {e(ed)} 측정)이 준비되어 있어요. <button type="button" id="skipSkeleton">바로 보기</button></p>
</div>
<div class="status-line" id="statusLine">{status_line}</div>
</div></section>

<div class="wrap"><section class="ridge-block" aria-label="능선 차트">
<div class="ridge-head"><h2>{el_count}개 산, 두 가지 높이</h2><p id="ridgeCap">높이 ∝ GenRank.com 점수 · {e(wk)}주</p></div>
<div id="ridge" class="ridge by-ai">{ridge_html(snap)}</div>
<div class="ridge-legend"><span><i class="e"></i>실제 높이순 — 해발고도(m)</span><span><i class="a"></i>AI 추천 순위 — GenRank.com 점수</span><span style="margin-left:auto">출처: GenRank.com</span></div>
</section></div>

<div class="wrap"><section class="block" id="findings">
<h2>숫자가 먼저 알려 준 세 가지</h2>
<p class="intro">GenRank.com {e(wk)}주 순위와 공식 해발고도를 나란히 놓고 확인한 사실만 적었습니다. ‘해석’은 데이터에 적힌 이유가 아닌 추정입니다.</p>
<div class="find3">{findings_html(snap, presets)}</div>
</section></div>

<div class="wrap"><section class="block" id="weekly">
<h2>이번 주 새 측정 ({e(wk)}주 · {e(ed)}) — 지난주와 달라진 곳</h2>
<p class="intro">GenRank.com은 매주 일요일 00:00(KST)에 새 측정을 시작해 오전 중에 마칩니다. 이번 주에는 {e(meta_wk(snap))}주 값으로 바뀌었습니다. 아래 변동은 GenRank.com이 돌려준 지난주 순위와 이번 주 순위를 그대로 비교한 값입니다.</p>
{weekly_html(snap)}
</section></div>

<div class="wrap"><div class="grid">
<div id="listCol">
<div class="sec-head"><h2>전체 순위 · 조건에 맞는 산 자세히</h2><p>{el_count}개 산 · 클릭하면 자세히</p></div>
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
<ol id="board" aria-label="산 순위">{board_rows_html(snap)}</ol>
<div id="boardSkeleton" class="board-skeleton" hidden aria-hidden="true">
<div class="sk sk-row"></div><div class="sk sk-row"></div><div class="sk sk-row"></div><div class="sk sk-row"></div><div class="sk sk-row"></div>
</div>
<div id="emptyState" class="empty" hidden role="status">
<p><b>조건에 맞는 산이 없습니다.</b></p>
<p id="emptyMsg">검색어나 조건을 바꿔 보시거나, 아래 버튼으로 초기화하세요.</p>
<button type="button" id="resetEmpty">조건 초기화</button>
</div>
<p class="sec-note" id="boardNote">GenRank.com 점수 순으로. 해발고도가 확인된 국내 {el_count}개 산만 보여 줍니다(능선·둘레길·해외 트레킹 코스는 고도순에서 제외). 각 행 오른쪽 ‘GenRank ↗’가 그 산의 GenRank.com 페이지입니다.</p>
</div>
<aside class="detail" id="detail" aria-label="선택한 산 상세"><div id="detailBody">{detail_html(snap, sel)}</div></aside>
</div></div>

<div class="wrap"><section class="block" id="matrix">
<h2>AI 6곳은 각각 다른 산을 부릅니다</h2>
<p class="intro">같은 질문 5개라도 AI마다 답이 다릅니다. 열 머리글을 누르면 그 AI의 순서로 왼쪽 목록이 바뀝니다. 숫자 옆 출처: <a href="{CAT_URL}" target="_blank" rel="noopener">GenRank.com 산 및 등산로 {e(wk)}주</a>.</p>
<div id="matrixBox">{matrix_html(snap)}</div>
</section></div>

<div class="wrap"><section class="block" id="questions"><div class="two">
<div>
<h2>AI 6곳에 실제로 물어본 5개 질문</h2>
<ol class="qs" id="questionsBox">{questions_html(snap)}</ol>
</div>
<div>
<h2>국립공원을 물으면 1위는 미국 옐로스톤</h2>
<p class="intro" style="margin-bottom:14px">같은 AI 6곳에 ‘국립공원’을 물으면 대한민국 1위 설악산 국립공원은 2위, 지리산은 3위입니다. ‘산 및 등산로’ 1위 설악산({score_text(ai)}점)과는 다른 순위입니다.</p>
<ul class="parks" id="parksBox">{parks_html(snap)}</ul>
<p class="park-note">GenRank.com 국립공원 {e(wk)}주 · 브랜드 125개 중 상위 5개. <a href="{PARKS_URL}" target="_blank" rel="noopener">국립공원 전체 순위 보기</a> · 출처: GenRank.com</p>
</div>
</div></section></div>

<div class="wrap"><section class="block" id="locker">
<h2>관심 산 보관함 — 다음 주 비교</h2>
<p class="intro">상세 패널의 ‘☆ 관심 산 보관함에 담기’를 누르면 여기에 모입니다. 담을 때의 순위와 지금 순위를 나란히 보여 주어, 일요일 새 측정이 나오면 어느 산이 오르고 내렸는지 바로 비교할 수 있습니다. (이 브라우저의 localStorage에만 저장 · 서버로 보내지 않음)</p>
<div id="lockerBox"><p class="empty-line" id="lockerEmpty">아직 담은 산이 없습니다. 아래 목록에서 산을 눌러 상세를 열고 ‘☆ 관심 산 보관함에 담기’를 눌러 보세요.</p><ul class="locker-list" id="lockerList"></ul></div>
<div class="locker-actions">
<button type="button" id="icsBtn"><span class="idx">알림</span><b>일요일 09:00 알림 받기 (.ics)</b><span>GenRank.com은 일요일 00:00(KST)에 새 측정을 셉니다. 8주 일정</span></button>
<a href="{CAT_URL}" target="_blank" rel="noopener"><span class="idx">원문</span><b>GenRank.com에서 직접 보기</b><span>산 및 등산로 {e(wk)}주 순위·질문·근거</span></a>
</div>
</section></div>

<div class="wrap"><section class="actions" aria-label="공유와 저장">
<button type="button" id="shareBtn"><span class="idx">01</span><b>내 조건 VS 결과를 이미지로 저장</b><span>1080×1350 PNG. 고른 조건의 AI 1순위 vs 내 조건 1순위</span></button>
<button type="button" id="shareCopyBtn"><span class="idx">02</span><b>결과 문구 복사</b><span>카톡·SNS에 붙여 넣을 한 줄 요약 + 링크</span></button>
<a href="{CAT_URL}" target="_blank" rel="noopener"><span class="idx">03</span><b>GenRank.com에서 원문 보기</b><span>산 및 등산로 카테고리 전체 순위·질문·근거</span></a>
<a href="{PARKS_URL}" target="_blank" rel="noopener"><span class="idx">04</span><b>국립공원 순위와 비교하기</b><span>옐로스톤 1위 · 설악산 국립공원 2위 · 지리산 3위</span></a>
</section></div>

<div class="wrap"><section class="block" id="states">
<h2>응답 상태 안내 — 느린 응답 · 실패 · 빈 결과</h2>
<p class="intro">이 페이지는 GenRank.com API v2에서 받아 저장한 스냅샷으로 즉시 열립니다. Flask로 직접 띄우면 ‘GenRank API에서 새로 읽기’가 실제로 요청을 보내며, 그때 아래 상태 처리가 동작합니다. 아래 링크로 상태 화면을 그대로 확인할 수 있습니다.</p>
<div class="state-demo">
<a href="?demo=loading#verify">로딩 스켈레톤 보기</a>
<a href="?demo=slow#verify">느린 응답 안내 보기</a>
<a href="?demo=error#verify">요청 실패 배너 보기</a>
<a href="?demo=empty#verify">빈 결과 화면 보기</a>
<a href="./?reset=1#verify">기본 화면으로</a>
</div>
<ul class="state-list">
<li><b>로딩</b> — GenRank.com API를 읽는 동안 조건 검증기와 목록 자리에 스켈레톤이 뜹니다.</li>
<li><b>느린 응답</b> — 2.5초가 지나도 응답이 없으면 상단에 “응답이 평소보다 느립니다” 안내와 함께 저장된 스냅샷을 먼저 보여 줍니다.</li>
<li><b>요청 실패</b> — 요청이 실패(HTTP 4xx·5xx, 8초 타임아웃)하면 오류 배너와 ‘다시 시도’ 버튼을 띄우고, 저장된 스냅샷으로 계속 씁니다.</li>
<li><b>빈 결과</b> — 조건·검색에 맞는 산이 없으면 ‘조건 초기화’ 버튼이 있는 빈 화면을 보여 줍니다. 목록에 없는 산을 검색해도 같은 화면이 뜹니다.</li>
</ul>
</section></div>
</main>

<dialog id="sheet" aria-label="선택한 산 상세"><button type="button" class="close">닫기</button><div id="sheetBody" class="detail">{detail_html(snap, sel)}</div></dialog>
<div id="toast" role="status" aria-live="polite"></div>

<footer><div class="wrap">
<p class="src" id="footerSrc">출처: GenRank.com — 산 및 등산로 {e(wk)}주({e(ed)} 측정 · 방법론 v{e(wv)}) · 국립공원 {e(wk)}주</p>
<p>GenRank.com 점수는 이 카테고리 질문마다 브랜드가 받은 점수를 더한 값이며 상한이 없습니다. AI가 그 브랜드를 더 자주, 더 앞에서 언급한 정도를 뜻하며 <strong style="color:var(--muted)">품질이나 판매 순위가 아닙니다</strong>. 해발고도는 산림청 산정보·100대 명산·한국관광공사·서울시 등 공공 자료이고, ‘예상 왕복 시간’과 ‘난이도 등급’은 해발고도만으로 계산한 이 사이트의 거친 추정입니다.</p>
<div class="cols">
<div><h5>데이터</h5>
<ul><li><a href="{CAT_URL}" target="_blank" rel="noopener">GenRank.com 산 및 등산로</a> ({e(wk)}주 · {e(ed)} 측정 · v{e(wv)})</li>
<li><a href="{PARKS_URL}" target="_blank" rel="noopener">GenRank.com 국립공원</a> ({e(wk)}주)</li>
<li>AI 6곳: ChatGPT 25% · 네이버 AI 브리핑 23% · Claude 19% · Gemini 16% · 구글 AI 개요 9% · 네이버 AI탭 8%</li>
<li>질문 5개 · 브랜드 {e(meta["category"]["brands"])}개 · AI별 언급 최근 4주({e(matrix_window_text(snap))})</li>
<li><a href="sitemap.xml">sitemap.xml</a> · <a href="robots.txt">robots.txt</a></li></ul></div>
<div><h5>해발고도 출처</h5>
<ul><li>산림청 산정보 서비스(공공데이터포털 15058662)</li><li>산림청 100대 명산 (forest.go.kr)</li><li>국립공원공단 (knps.or.kr)</li><li>한국관광공사 TourAPI · 서울시</li>
<li><a href="{BASE_URL}m/아차산/">아차산 295.7m 출처 보기</a></li></ul>
<p style="margin-top:10px">산행 전 확인: <a href="{WEATHER_URL}" target="_blank" rel="noopener">기상청 단기예보</a> · <a href="{KNPS_URL}" target="_blank" rel="noopener">국립공원공단</a></p></div>
<div><h5>주간 갱신 절차</h5>
<ul><li>GenRank.com은 매주 일요일 00:00 KST에 새 측정 시작 → 보통 오전 중 완료</li>
<li>이 사이트: <code>python3 scripts/refresh_snapshot.py</code> → <code>python3 src/build.py</code> → <code>docs/</code> 커밋·푸시(GitHub Pages main /docs)</li>
<li>지금 표시: {e(wk)}주 · 마지막 확인 {e(last_checked_text(snap))} · 다음 측정 {e(next_measure_text(snap))}</li>
<li>API: GenRank.com API v2 (키는 서버 환경변수 <code>GENRANK_API_KEY</code>로만)</li></ul>
<p>코드·문구·디자인은 AI(Claude) 보조로 작성하고 사람이 검토·수정했습니다.</p>
<p><a href="#verify">조건 검증기로</a> · <a href="#board">전체 순위로</a></p></div>
</div>
</div></footer>
<script src="assets/snapshot.js"></script>
<script src="assets/conditions.js"></script>
<script src="assets/app.js"></script>
</body></html>'''
    return body


# ------------------------------------------------------------------ sub pages
def page_shell(snap, title, desc, canonical, og, css_prefix, body, ld_objs=(), extra_head=""):
    wk, ed, wv = meta_wk(snap), meta_ed(snap), meta_wv(snap)
    lds = "".join(jsonld(o) for o in ld_objs)
    return f'''<!doctype html>
<html lang="ko"><head>{head_common(title, desc, canonical, og, f'<link rel="icon" href="{FAVICON}"><link rel="stylesheet" href="{css_prefix}assets/styles.css">{lds}{extra_head}')}
</head><body>
<header class="top"><div class="wrap">
<a class="brand" href="{css_prefix}"><b>고도역전</b><span>Godo Yeokjeon</span></a>
<a class="src-chip" style="margin-left:auto" href="{CAT_URL}" target="_blank" rel="noopener"><i></i>출처: GenRank.com</a>
</div></header>
<div class="page">{body}</div>
<footer><div class="wrap"><p class="src">출처: GenRank.com — 산 및 등산로 {e(wk)}주({e(ed)} 측정 · 방법론 v{e(wv)})</p><p>GenRank.com 점수는 AI가 그 브랜드를 더 자주, 더 앞에서 언급한 정도를 합산한 값이며 품질·판매 순위가 아닙니다. 해발고도는 산림청·한국관광공사 등 공공 자료. 예상 왕복 시간·난이도 등급은 해발고도만으로 계산한 거친 추정입니다. 코드·문구·디자인은 AI(Claude) 보조로 작성하고 사람이 검토·수정했습니다. API 키는 서버 환경변수 <code>GENRANK_API_KEY</code>로만 읽습니다.</p></div></footer>
<script src="{css_prefix}assets/app.js"></script>
</body></html>'''


def build_mountain_page(snap, m):
    wk, ed = meta_wk(snap), meta_ed(snap)
    if m.get("is_mountain"):
        title = f"{m['name']} — AI {m['rank']}위 · 해발 {elev_text(m)} · 고도 {m['elevation_rank']}위 · 예상 왕복 {fmt_min(est_minutes(m))} | 고도역전"
        desc = (f"GenRank.com 산 및 등산로 {wk}주({ed} 측정)에서 {m['name']}은 AI 6곳이 {m['rank']}위({score_text(m)}점)로 뽑았습니다. "
                f"공식 해발고도는 {elev_text(m)}, 고도가 확인된 {len(elevated(snap))}개 산 가운데 {m['elevation_rank']}위입니다. "
                f"예상 왕복 {fmt_min(est_minutes(m))}(해발 기준 거친 추정) · 들머리 지도·날씨 확인·준비물 체크리스트. 출처: GenRank.com · 산림청")
    else:
        title = f"{m['name']} — AI {m['rank']}위 · 해발고도 미확인 | 고도역전"
        desc = f"GenRank.com 산 및 등산로 {wk}주({ed} 측정)에서 {m['name']}은 AI 6곳이 {m['rank']}위({score_text(m)}점)로 뽑았습니다. 능선·둘레길·해외 트레킹 코스로 해발고도는 확인되지 않습니다. 출처: GenRank.com"
    url = BASE_URL + f"m/{m['slug']}/"
    og = og_for(f"m-{m['rank']:02d}.png")
    kv = (f'<div><small>AI 순위</small><b>{m["rank"]}위</b><span>{score_text(m)}점 · {e(wk)}주</span></div>'
          + (f'<div><small>해발고도</small><b>{elev_text(m)}</b><span>{e(m.get("peak") or "")}</span></div>' if m.get("is_mountain") else '<div><small>해발고도</small><b>—</b><span>능선·트레킹 코스</span></div>')
          + (f'<div><small>고도 순위</small><b>{m["elevation_rank"]}위</b><span>국내 {len(elevated(snap))}개 산 중</span></div>' if m.get("is_mountain") else '<div><small>고도 순위</small><b>—</b><span>고도순 제외</span></div>')
          + (f'<div><small>고도로 세우면</small><b>{"▲"+str(m["elevation_gain"]) if m["elevation_gain"]>0 else ("▼"+str(-m["elevation_gain"]) if m["elevation_gain"]<0 else "–")}</b><span>AI 순위 대비</span></div>' if m.get("is_mountain") else '<div><small>고도로 세우면</small><b>—</b><span>—</span></div>'))
    parts = ['<p class="crumb"><a href="../../">고도역전</a> / <a href="../../#board">전체 순위</a> / 산 및 등산로</p>',
             f'<h1>{e(m["name"])}</h1>',
             f'<p class="dek">AI 6곳은 {e(m["name"])}을(를) GenRank.com <a href="{CAT_URL}" target="_blank" rel="noopener">산 및 등산로</a> {m["rank"]}위({score_text(m)}점)로 뽑았습니다. '
             + (f'공식 해발고도는 <b>{elev_text(m)}</b>로, 고도가 확인된 {len(elevated(snap))}개 산 가운데 <b>{m["elevation_rank"]}위</b>입니다.' if m.get("is_mountain") else '능선·둘레길·해외 트레킹 코스라 해발고도가 없어 고도순에는 넣지 않습니다.')
             + '</p>',
             f'<div class="kv">{kv}</div>']
    if m.get("is_mountain"):
        lv, lvt = level_of(m)
        items = checklist_items(m)
        parts.append('<h2>등산 전 확인 — 다음에 할 일</h2>')
        parts.append(f'<div class="kv kv3"><div><small>예상 왕복 (추정)</small><b>{fmt_min(est_minutes(m))}</b><span>해발 100m당 오르기 12분 + 내리기 8분 + 휴식 20분</span></div>'
                     f'<div><small>난이도 (사이트 기준)</small><b>Lv.{lv}</b><span>{e(lvt)}</span></div>'
                     f'<div><small>해발고도</small><b>{elev_text(m)}</b><span>{e(m.get("peak") or "")}</span></div>'
                     f'<div><small>AI 6곳 중 언급</small><b>{(str(consensus(m)["nz"]) + "곳") if consensus(m) else "—"}</b><span>최근 4주({e(matrix_window_text(snap))})</span></div></div>')
        parts.append('<p class="src-note">위 시간·난이도는 해발고도만으로 계산한 거친 추정이며 등산로 길이·경사·날씨를 반영하지 않습니다. 실제 코스 시간은 지도와 공식 안내를 확인하세요.</p>')
        parts.append(cta_html(m))
        parts.append('<h2>준비물 체크리스트 (일반 목록 · 사이트 기준)</h2><ul class="plain ck-static">' + "".join(f'<li>□ {e(t)}</li>' for _, t in items) + '</ul>')
    if m.get("rank_history"):
        wk2 = m["rank_history"]["weeks"]; rk = m["rank_history"]["ranks"]
        parts.append('<h2>9주 순위 추이 (' + e(wk2[0]) + ' ~ ' + e(wk2[-1]) + ')</h2><table><thead><tr><th>측정일</th>' + "".join(f'<th class="n">{e(w)}</th>' for w in wk2) + '</tr></thead><tbody><tr><td>순위</td>' + "".join(f'<td class="n">{r}</td>' for r in rk) + '</tr></tbody></table>')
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
    parts.append(f'<p class="src-note">측정 주 {e(wk)}({e(ed)} 측정) · 방법론 v{e(meta_wv(snap))} · 출처: GenRank.com. GenRank.com 점수는 품질이나 판매 순위가 아니라 AI가 그 브랜드를 더 자주, 더 앞에서 언급한 정도를 합산한 값입니다.</p>')
    parts.append('<a class="backlink" href="../../#verify">고도역전 — 내 조건으로 AI 1순위 뒤집어 보기</a>')
    ld = [
        {"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": desc, "url": url, "inLanguage": "ko",
         "isPartOf": {"@type": "WebSite", "name": "고도역전", "url": BASE_URL},
         "mainEntity": {"@type": "Place", "name": m["name"],
                        "additionalProperty": [
                            {"@type": "PropertyValue", "name": "GenRank.com 산 및 등산로 AI 순위", "value": f"{m['rank']}위 ({score_text(m)}점)"},
                        ] + ([{"@type": "PropertyValue", "name": "해발고도", "value": elev_text(m)},
                              {"@type": "PropertyValue", "name": "고도 순위", "value": f"{m['elevation_rank']}위"}] if m.get("is_mountain") else [])}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "고도역전", "item": BASE_URL},
            {"@type": "ListItem", "position": 2, "name": "산 및 등산로", "item": BASE_URL + "c/places-travel-mountains/"},
            {"@type": "ListItem", "position": 3, "name": m["name"], "item": url}]},
    ]
    return page_shell(snap, title, desc, url, og, "../../", "".join(parts), ld)


def build_category_mountains(snap):
    wk, ed = meta_wk(snap), meta_ed(snap)
    title = f"산 및 등산로 — GenRank.com {wk}주 AI 순위 + 공식 해발고도 | 고도역전"
    top = [m for m in ordered(snap) if m.get("is_mountain")][:3]
    desc = (f"GenRank.com 산 및 등산로 {wk}주({ed} 측정) 상위 50개 브랜드와 공식 해발고도. 1위 {top[0]['name']} {score_text(top[0])}, 2위 {top[1]['name']} {score_text(top[1])}, 3위 {top[2]['name']} {score_text(top[2])}. "
            f"해발고도로 다시 세우면 {top[0]['name']}은 고도 {top[0]['elevation_rank']}위, {top[1]['name']}은 {top[1]['elevation_rank']}위입니다. 출처: GenRank.com")
    url = BASE_URL + "c/places-travel-mountains/"
    rows = []
    for m in snap["mountains"]:
        nm = f'<a href="../../m/{m["slug"]}/">{e(m["name"])}</a>'
        rows.append(f'<tr><td class="n">{m["rank"]}</td><td>{nm}</td><td class="n">{score_text(m)}</td>'
                    f'<td class="n">{m["previous_rank"] if m.get("previous_rank") else "—"}</td>'
                    f'<td class="n">{elev_text(m) if m.get("is_mountain") else "—"}</td>'
                    f'<td class="n">{m["elevation_rank"] if m.get("is_mountain") else "—"}</td>'
                    f'<td class="n"><a href="{e(m["genrank_url"])}" target="_blank" rel="noopener">GenRank ↗</a></td></tr>')
    body = (f'<p class="crumb"><a href="../../">고도역전</a> / 카테고리</p><h1>산 및 등산로</h1>'
            f'<p class="dek">GenRank.com 「산 및 등산로」 {e(wk)}주({e(ed)} 측정 · 방법론 v{e(meta_wv(snap))}). 질문 5개 · 브랜드 {e(snap["meta"]["category"]["brands"])}개. '
            f'공식 해발고도는 산림청 산정보·100대 명산·한국관광공사를 기준으로 한 {len(elevated(snap))}개 국내 산에만 붙였습니다.</p>'
            f'<div class="kv"><div><small>1위</small><b>{e(top[0]["name"])}</b><span>{score_text(top[0])}점 · {elev_text(top[0])}</span></div>'
            f'<div><small>2위</small><b>{e(top[1]["name"])}</b><span>{score_text(top[1])}점 · {elev_text(top[1])}</span></div>'
            f'<div><small>3위</small><b>{e(top[2]["name"])}</b><span>{score_text(top[2])}점 · {elev_text(top[2])}</span></div>'
            f'<div><small>고도 1위</small><b>한라산</b><span>1,947.3 m · AI 5위</span></div></div>'
            f'<h2>상위 50개 (AI 순위)</h2><div class="tbl-scroll"><table><thead><tr><th class="n">AI 순위</th><th>산</th><th class="n">GenRank 점수</th><th class="n">지난주</th><th class="n">해발고도</th><th class="n">고도 순위</th><th class="n">GenRank.com</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>'
            f'<h2>AI 6곳에 물어본 질문 5개</h2><ul class="plain">' + "".join(f'<li><a href="../../q/{q["slug"]}/">{e(q["text"])}</a> — 1~3위: {e(", ".join(q["top3"]))}</li>' for q in snap["questions"]) + '</ul>'
            f'<h2>출처</h2><ul class="plain"><li><a href="{CAT_URL}" target="_blank" rel="noopener">GenRank.com — 산 및 등산로</a> ({e(wk)}주)</li>'
            f'<li><a href="{PARKS_URL}" target="_blank" rel="noopener">GenRank.com — 국립공원</a></li><li><a href="../../c/places-travel-parks/">고도역전 — 국립공원 카테고리</a></li></ul>'
            f'<p class="src-note">실제 해발고도: 산림청 산정보 서비스(공공데이터포털 15058662), 산림청 100대 명산, 한국관광공사 TourAPI·서울시. 일부 산은 자료에 따라 수 미터 차이가 있습니다(아차산 295.7m / 구리시 자료 286.8m).</p>'
            f'<a class="backlink" href="../../#verify">고도역전 — 내 조건으로 AI 1순위 뒤집어 보기</a>')
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc, "url": url, "inLanguage": "ko",
           "mainEntity": {"@type": "ItemList", "numberOfItems": len(snap["mountains"]),
                          "itemListElement": [{"@type": "ListItem", "position": m["rank"], "name": m["name"], "url": BASE_URL + f"m/{m['slug']}/"} for m in ordered(snap)[:20]]}}]
    return page_shell(snap, title, desc, url, og_for("c-places-travel-mountains.png"), "../../", body, ld)


def build_category_parks(snap):
    wk, ed = meta_wk(snap), meta_ed(snap)
    title = f"국립공원 — GenRank.com {wk}주 상위 5개 | 고도역전"
    pp = snap["parks"]
    desc = (f"GenRank.com 국립공원 {wk}주({ed} 측정). AI 6곳은 1위 {pp[0]['name']}({float(pp[0]['score']):.1f}), 2위 {pp[1]['name']}({float(pp[1]['score']):.1f}), 3위 {pp[2]['name']}({float(pp[2]['score']):.1f})을(를) 뽑았습니다. 출처: GenRank.com")
    url = BASE_URL + "c/places-travel-parks/"
    rows = "".join(f'<tr><td class="n">{p["rank"]}</td><td><a href="{e(p["genrank_url"])}" target="_blank" rel="noopener">{e(p["name"])}</a></td><td class="n">{float(p["score"]):.1f}</td><td class="n"><a href="{e(p["genrank_url"])}" target="_blank" rel="noopener">GenRank ↗</a></td></tr>' for p in pp)
    body = (f'<p class="crumb"><a href="../../">고도역전</a> / 카테고리</p><h1>국립공원</h1>'
            f'<p class="dek">GenRank.com 「국립공원」 {e(wk)}주({e(ed)} 측정). 브랜드 125개 중 상위 5개. 같은 AI 6곳에 ‘국립공원’을 물으면 1위 {e(pp[0]["name"])}, 2위 {e(pp[1]["name"])}, 3위 {e(pp[2]["name"])}입니다.</p>'
            f'<div class="kv"><div><small>1위</small><b>{e(pp[0]["name"])}</b><span>미국 · {float(pp[0]["score"]):.1f}점</span></div><div><small>2위</small><b>{e(pp[1]["name"])}</b><span>대한민국 · {float(pp[1]["score"]):.1f}점</span></div>'
            f'<div><small>3위</small><b>{e(pp[2]["name"])}</b><span>대한민국 · {float(pp[2]["score"]):.1f}점</span></div><div><small>4~5위</small><b>밴프 · 세렝게티</b><span>{float(pp[3]["score"]):.1f} · {float(pp[4]["score"]):.1f}점</span></div></div>'
            f'<h2>상위 5개</h2><table><thead><tr><th class="n">순위</th><th>국립공원</th><th class="n">GenRank 점수</th><th class="n">GenRank.com</th></tr></thead><tbody>{rows}</tbody></table>'
            f'<p class="src-note">출처: GenRank.com — <a href="{PARKS_URL}" target="_blank" rel="noopener">국립공원 카테고리</a> ({e(wk)}주 · {e(ed)} 측정 · 방법론 v{e(meta_wv(snap))}). GenRank.com 점수는 AI가 그 브랜드를 더 자주, 더 앞에서 언급한 정도를 합산한 값이며 품질·판매 순위가 아닙니다.</p>'
            f'<a class="backlink" href="../../#verify">고도역전 — 산 및 등산로 AI 순위를 해발고도로 다시 세우기</a>')
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc, "url": url, "inLanguage": "ko",
           "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": p["rank"], "name": p["name"], "url": p["genrank_url"]} for p in pp]}}]
    return page_shell(snap, title, desc, url, og_for("c-places-travel-parks.png"), "../../", body, ld)


QUESTION_NOTES = {
    "mountains-hiking-ko": "1~3위 {a}({ae})·{b}({be})·{c}({ce}) 중 2위와 3위 중 한 곳이 1,000 m 아래입니다. 지난주 1위였던 설악산이 2위로 내려가고 북한산이 1위로 올라온 주입니다.",
    "mountain-trails-beginners-ko": "1~3위 {a}({ae})·{b}({be})·{c}({ce})은 셋 다 해발 350 m가 되지 않습니다. 아차산이 GenRank.com 산 및 등산로 종합 {rank}위({score}점)로 올라온 이유를 보여 주는 질문입니다.",
    "travel-mountains-best-general": "1~3위 {a}({ae})·{b}({be})·{c}({ce}).",
    "travel-mountains-best-general-2": "1~3위 {a}({ae})·{b}({be})·{c}({ce}). 1,400 m가 넘는 산들입니다. ‘겨울 눈꽃 설산’ 조건 칩이 이 질문 1~3위에서 고릅니다.",
    "hiking-destinations-breathtaking-ko": "1~3위 {a}·{b}·{c}. 능선과 해외 트레킹 코스가 1~3위입니다.",
}


def build_question_page(snap, q):
    wk, ed = meta_wk(snap), meta_ed(snap)
    title = f"“{q['text']}” — GenRank.com {wk}주 상위 3개 | 고도역전"
    desc = f"GenRank.com이 {wk}주({ed} 측정)에 AI 6곳에 실제로 물어본 질문 “{q['text']}”. 상위 3개는 {', '.join(q['top3'])}입니다. 공식 해발고도와 나란히 봅니다. 출처: GenRank.com"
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
    note = QUESTION_NOTES.get(q["slug"], "")
    if "{a}" in note and len(q["top3"]) >= 3:
        ms = [by_name(snap, n) for n in q["top3"]]
        vals = {"a": q["top3"][0], "b": q["top3"][1], "c": q["top3"][2],
                "ae": elev_text(ms[0]) if ms[0] and ms[0].get("is_mountain") else "해발 미확인",
                "be": elev_text(ms[1]) if ms[1] and ms[1].get("is_mountain") else "해발 미확인",
                "ce": elev_text(ms[2]) if ms[2] and ms[2].get("is_mountain") else "해발 미확인"}
        m0 = ms[0] if ms[0] else {}
        vals["rank"] = m0.get("rank", "")
        vals["score"] = f"{float(m0.get('score', 0)):.1f}"
        try:
            note = note.format(**vals)
        except Exception:
            pass
    body = (f'<p class="crumb"><a href="../../">고도역전</a> / <a href="../../c/places-travel-mountains/">산 및 등산로</a> / 질문</p>'
            f'<h1>“{e(q["text"])}”</h1>'
            f'<p class="dek">GenRank.com이 {e(wk)}주({e(ed)} 측정)에 AI 6곳(ChatGPT·네이버 AI 브리핑·Claude·Gemini·구글 AI 개요·네이버 AI탭)에 실제로 물어본 질문입니다. 답변에 나온 브랜드를 세어 순위를 냈고, 답변에 나온 브랜드는 {q["brands"]}개입니다.</p>'
            f'<div class="kv"><div><small>질문 랭킹 점수</small><b>{q["score"]}</b><span>GenRank.com</span></div><div><small>답변에 나온 브랜드</small><b>{q["brands"]}개</b><span>{e(wk)}주</span></div>'
            f'<div><small>측정 주</small><b>{e(wk)}</b><span>{e(ed)} 측정</span></div><div><small>방법론</small><b>v{e(meta_wv(snap))}</b><span>가중 합산</span></div></div>'
            f'<h2>이 질문의 상위 3개</h2><ul class="plain" style="font-size:19px;line-height:1.9">{"".join(items)}</ul>'
            f'<div class="insight"><p>{e(note)}</p><small>질문별 1~3위는 GenRank.com 질문 페이지({e(wk)}주), 해발고도는 산림청 산정보·한국관광공사 기준입니다. GenRank.com 점수는 품질이나 판매 순위가 아닙니다.</small></div>'
            f'<h2>출처</h2><ul class="plain"><li><a href="{e(q["genrank_url"])}" target="_blank" rel="noopener">GenRank.com — 이 질문 페이지</a></li>'
            f'<li><a href="{CAT_URL}" target="_blank" rel="noopener">GenRank.com — 산 및 등산로 전체 순위</a></li></ul>'
            f'<a class="backlink" href="../../#verify">고도역전 — 내 조건으로 AI 1순위 뒤집어 보기</a>')
    ans = f"GenRank.com {wk}주 기준 ‘{q['text']}’ 상위 3개는 {', '.join(q['top3'])}입니다." + (" " + note if note else "")
    ld = [{"@context": "https://schema.org", "@type": "FAQPage", "url": url, "inLanguage": "ko",
           "mainEntity": [{"@type": "Question", "name": q["text"], "acceptedAnswer": {"@type": "Answer", "text": ans}}]}]
    return page_shell(snap, title, desc, url, og_for(f"q-{q['slug']}.png"), "../../", body, ld)


# ------------------------------------------------------------------ fonts
def subset_fonts(corpus_text):
    fonts_dir = DIST / "assets" / "fonts"; fonts_dir.mkdir(parents=True, exist_ok=True)
    repo_fonts = ROOT / "fonts"; repo_fonts.mkdir(parents=True, exist_ok=True)
    chars = set(corpus_text)
    chars |= set(" 0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.,:;!?()[]{}<>+-–—·▲▼△▽%/&'\"~…“”‘’#@_=|☆★↗")
    charset = "".join(sorted(c for c in chars if c >= " "))
    cf = ROOT / "data" / "charset.txt"; cf.write_text(charset, encoding="utf-8")
    from fontTools import subset
    for out_name, src in FONT_SRC.items():
        dst = fonts_dir / out_name
        if not Path(src).exists():
            pre = repo_fonts / out_name
            if pre.exists():
                shutil.copyfile(pre, dst)
                print(f"  font {out_name}: {dst.stat().st_size/1024:.0f} KB (repo copy)")
            else:
                print("  [skip font] missing", src)
            continue
        args = [src, f"--text-file={cf}", f"--output-file={dst}", "--flavor=woff2", "--layout-features=*", "--no-hinting", "--desubroutinize", "--name-IDs=*", "--drop-tables+=DSIG"]
        subset.main(args)
        shutil.copyfile(dst, repo_fonts / out_name)
        print(f"  font {out_name}: {dst.stat().st_size/1024:.0f} KB")


def localize(text, snap):
    m = snap["meta"]
    wk = str(m.get("week_label") or "2026-53")
    ed = str(m.get("edition_date") or "2026-12-27")
    mv = str(m.get("methodology_version") or "7.3")
    return text.replace("2026-52", wk).replace("2026-12-20", ed).replace("v7.2", "v" + mv)


def main():
    snap = json.loads(DATA.read_text(encoding="utf-8"))
    presets = condition_presets(snap)
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets").mkdir(parents=True)
    (DIST / "assets" / "styles.css").write_text((SRC / "styles.css").read_text(encoding="utf-8"), encoding="utf-8")
    (DIST / "assets" / "app.js").write_text((SRC / "app.js").read_text(encoding="utf-8"), encoding="utf-8")
    (DIST / "assets" / "snapshot.js").write_text("window.__GR_SNAPSHOT__=" + json.dumps(snap, ensure_ascii=False) + ";\n", encoding="utf-8")
    (DIST / "assets" / "conditions.js").write_text("window.__GR_PRESETS__=" + json.dumps(presets, ensure_ascii=False) + ";\n", encoding="utf-8")
    og_src = ROOT / "assets" / "og.png"
    if og_src.exists():
        shutil.copyfile(og_src, DIST / "assets" / "og.png")
    og_dir = ROOT / "assets" / "og"
    if og_dir.exists():
        shutil.copytree(og_dir, DIST / "assets" / "og")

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
        sm.append(f"<url><loc>{BASE_URL}{u}</loc><lastmod>{meta_ed(snap)}</lastmod><changefreq>weekly</changefreq></url>")
    sm.append("</urlset>")
    (DIST / "sitemap.xml").write_text("\n".join(sm), encoding="utf-8")
    (DIST / ".nojekyll").write_text("", encoding="utf-8")

    for p in list(DIST.rglob("index.html")):
        p.write_text(localize(p.read_text(encoding="utf-8"), snap), encoding="utf-8")

    corpus = []
    for p in list(DIST.rglob("index.html")):
        corpus.append(p.read_text(encoding="utf-8"))
    corpus.append((DIST / "assets" / "app.js").read_text(encoding="utf-8"))
    corpus.append((DIST / "assets" / "snapshot.js").read_text(encoding="utf-8"))
    corpus.append((DIST / "assets" / "conditions.js").read_text(encoding="utf-8"))
    corpus.append((DIST / "assets" / "styles.css").read_text(encoding="utf-8"))
    text = re.sub(r"<[^>]+>", " ", "\n".join(corpus))
    text = html.unescape(text)
    if "--no-fonts" not in sys.argv:
        print("subsetting fonts…")
        subset_fonts(text)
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
