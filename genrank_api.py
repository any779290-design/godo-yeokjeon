"""GenRank.com API v2로 고도역전 스냅샷을 다시 만드는 모듈.

- 키는 환경변수 GENRANK_API_KEY 에서만 읽습니다(저장소·화면에 노출하지 않음).
- 쓰는 API 경로(모두 GET, base https://www.genrank.com/api/v2):
    /categories/places-travel-mountains/rankings?language=ko&limit=50
    /categories/places-travel-mountains/matrix?language=ko&limit=15
    /categories/places-travel-mountains/history?language=ko&weeks=9&top=13
    /categories/places-travel-mountains/questions?language=ko&limit=50
    /categories/places-travel-mountains/graph?language=ko&nodes=50&min_answers=2
    /categories/places-travel-parks/rankings?language=ko&limit=50
    /runs?language=ko&weeks=1
    /models?language=ko            (선택: 가중치 확인)

질문별 1~3위는 API가 직접 주지 않아, GenRank.com 질문 페이지(/ko-kr/q/<slug>)에서
확인한 값을 data/question_top3.json 에 측정 주별로 적어 둡니다(있으면 그 값을 씁니다).
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request
import datetime
from pathlib import Path

API_BASE = "https://www.genrank.com/api/v2"
MOUNTAINS = "places-travel-mountains"
PARKS = "places-travel-parks"
ROOT_DIR = Path(__file__).resolve().parent
KST = datetime.timezone(datetime.timedelta(hours=9))
# API는 모델 이름(GPT-6 Luna 등)과 % 가중치(25, 23…)를 돌려줍니다. 화면에는 한국어 표기와 0~1 비율로 맞춰 씁니다.
SURFACE_KO = {"chatgpt": "ChatGPT", "naver_briefing": "네이버 AI 브리핑", "claude": "Claude",
              "gemini": "Gemini", "google_aio": "구글 AI 개요", "naver_tab": "네이버 AI탭"}


class GenRankError(RuntimeError):
    pass


def get(path, params, key, timeout=25):
    url = API_BASE + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + key,
        "Accept": "application/json",
        "User-Agent": "godo-yeokjeon/1.0 (+https://www.genrank.com/ko-kr/contest)",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as ex:
        try:
            msg = json.loads(ex.read().decode("utf-8")).get("error")
        except Exception:
            msg = str(ex)
        raise GenRankError(f"GET {path} → HTTP {ex.code}: {msg}")
    except Exception as ex:  # noqa: BLE001
        raise GenRankError(f"GET {path} → {ex}")


def _surface_key(name, model_id, idx):
    s = ((name or "") + " " + (model_id or "")).lower()
    if "chatgpt" in s or "openai" in s:
        return "chatgpt"
    if "브리핑" in s or "briefing" in s:
        return "naver_briefing"
    if "claude" in s or "anthropic" in s:
        return "claude"
    if "gemini" in s:
        return "gemini"
    if "개요" in s or "overview" in s:
        return "google_aio"
    if "탭" in s or "naver" in s:
        return "naver_tab"
    return ["chatgpt", "naver_briefing", "claude", "gemini", "google_aio", "naver_tab"][idx % 6]


def week_label_for(week_start):
    """GenRank.com 이 쓰는 주 표기(예: 2026-12-27 측정 → '2026-53').

    측정 주는 일요일에 시작하고(week_start=일요일), GenRank.com 공모전 페이지의
    '2026-53 주' 표기는 그 다음 날(월요일)이 속한 ISO 주 번호와 같습니다.
    (2026-12-20 → 다음 날 2026-12-21 → ISO 2026-52 ✓, 2026-12-27 → 2026-12-28 → 2026-53 ✓)
    """
    try:
        d = datetime.date.fromisoformat(week_start) + datetime.timedelta(days=1)
        y, wk = d.isocalendar()[:2]
        return f"{y}-{wk:02d}"
    except Exception:
        return ""


def build_snapshot(key, template):
    """API v2 응답을 고도역전 스냅샷 구조로 합칩니다. 해발고도는 template(검증된 값)에서 가져옵니다."""
    if not key:
        raise GenRankError("GENRANK_API_KEY 가 없습니다. https://www.genrank.com/api-key 에서 발급하세요.")
    tpl_by_name = {m["name"]: m for m in template["mountains"]}

    rk = get(f"/categories/{MOUNTAINS}/rankings", {"language": "ko", "limit": 50}, key)
    mx = get(f"/categories/{MOUNTAINS}/matrix", {"language": "ko", "limit": 15}, key)
    hs = get(f"/categories/{MOUNTAINS}/history", {"language": "ko", "weeks": 9, "top": 13}, key)
    qs = get(f"/categories/{MOUNTAINS}/questions", {"language": "ko", "limit": 50}, key)
    try:
        gr = get(f"/categories/{MOUNTAINS}/graph", {"language": "ko", "nodes": 50, "min_answers": 2}, key)
    except GenRankError:
        gr = {}
    pk = get(f"/categories/{PARKS}/rankings", {"language": "ko", "limit": 50}, key)
    try:
        runs = get("/runs", {"language": "ko", "weeks": 1}, key)
    except GenRankError:
        runs = {}

    surf_map, surfaces_out = {}, []
    for i, s in enumerate(mx.get("surfaces", [])):
        sk = _surface_key(s.get("name"), s.get("model_id"), i)
        surf_map[s.get("model_id")] = sk
        w = float(s.get("weight") or 0)
        if w > 1:  # API는 퍼센트(25)로 줌 → 0.25
            w = w / 100.0
        surfaces_out.append({"id": sk, "name": SURFACE_KO.get(sk, s.get("name") or sk),
                             "api_name": s.get("name") or "", "weight": round(w, 4)})
    surfaces_out.sort(key=lambda x: -x["weight"])

    mentions = {}
    for row in mx.get("rows", []):
        mentions[row["name"]] = {surf_map.get(c["model_id"], c["model_id"]): c["mentions"] for c in row.get("cells", [])}

    ent_by_id = {en["id"]: en["name"] for en in hs.get("entities", [])}
    hist_by_name = {}
    for p in hs.get("points", []):
        nm = ent_by_id.get(p.get("entity_id"))
        if nm:
            hist_by_name.setdefault(nm, {})[p["week_start"]] = p.get("rank")
    weeks = [w["week_start"] for w in hs.get("weeks", [])]

    # 4주 동시언급(graph API): 엔티티 id → 이름, 엣지 양방향
    gn_name = {n["id"]: n["name"] for n in gr.get("nodes", [])}
    gn_answers = {n["id"]: n.get("answers") for n in gr.get("nodes", [])}
    co_by_id = {}
    for e in gr.get("edges", []):
        for a, b in ((e.get("a"), e.get("b")), (e.get("b"), e.get("a"))):
            if a is None or b is None:
                continue
            co_by_id.setdefault(a, []).append((e.get("answers") or 0, gn_name.get(b)))
    gr_win = gr.get("window") or {}

    mountains = []
    for r in rk.get("rankings", []):
        nm = r["name"]
        t = tpl_by_name.get(nm, {})
        slug = r.get("slug") or t.get("slug") or nm
        m = {
            "rank": r["rank"],
            "name": nm,
            "slug": slug,
            "score": float(r["score"]),
            "previous_rank": r.get("previous_rank"),
            "genrank_url": "https://www.genrank.com/ko-kr/e/" + urllib.parse.quote(slug),
            "entity_id": r.get("id"),
            "is_mountain": bool(t.get("is_mountain")),
            "peak": t.get("peak"),
            "elevation_m": t.get("elevation_m"),
            "elevation_source": t.get("elevation_source"),
            "elevation_source_url": t.get("elevation_source_url"),
        }
        if nm in mentions:
            m["mentions_4w"] = mentions[nm]
        if nm in hist_by_name and weeks:
            m["rank_history"] = {"weeks": weeks, "ranks": [hist_by_name[nm].get(w) for w in weeks]}
        eid = r.get("id")
        if eid in co_by_id:
            pairs = sorted([p for p in co_by_id[eid] if p[1] and p[1] != nm], key=lambda p: -p[0])[:3]
            if pairs:
                m["comention_4w"] = {"answers": gn_answers.get(eid, 0),
                                      "with": [{"name": b, "answers": a} for a, b in pairs]}
        elif t.get("comention_4w"):
            m["comention_4w"] = t["comention_4w"]
        mountains.append(m)

    ms = sorted([m for m in mountains if m["is_mountain"]], key=lambda x: -x["elevation_m"])
    for i, m in enumerate(ms):
        m["elevation_rank"] = i + 1
    for m in mountains:
        if m["is_mountain"]:
            m["elevation_gain"] = m["rank"] - m["elevation_rank"]
        else:
            m["elevation_rank"] = None
            m["elevation_gain"] = None

    q_by_slug = {q["slug"]: q for q in qs.get("questions", [])}
    same_week = rk.get("week_start") == template["meta"]["week_start"]
    week_start = rk.get("week_start")
    week_label = week_label_for(week_start)
    # 질문별 1~3위: GenRank.com 질문 페이지에서 확인한 주별 값(data/question_top3.json)
    top3_file = ROOT_DIR / "data" / "question_top3.json"
    top3_map = {}
    if top3_file.exists():
        try:
            top3_map = json.loads(top3_file.read_text(encoding="utf-8"))
        except Exception:
            top3_map = {}
    week_top3 = top3_map.get(week_start) or {}
    questions = []
    for q in template["questions"]:
        a = q_by_slug.get(q["slug"])
        qq = dict(q)
        if a:
            qq["text"] = a.get("text") or q["text"]
            try:
                qq["score"] = round(float((a.get("rank") or {}).get("score", q["score"])), 1)
            except Exception:
                pass
        if q["slug"] in week_top3:
            qq["top3"] = list(week_top3[q["slug"]][:3])
            qq["top3_source"] = "GenRank.com 질문 페이지 · " + week_start + " 주"
        elif same_week:
            qq["top3"] = list(q["top3"])
        else:
            qq["top3"] = []
        questions.append(qq)

    # 국립공원: slug 로 GenRank.com 엔티티 페이지 주소를 만듦
    url_by_name = {p["name"]: p["genrank_url"] for p in template["parks"]}
    parks = []
    for p in pk.get("rankings", [])[:5]:
        slug = p.get("slug") or ""
        url = ("https://www.genrank.com/ko-kr/e/" + urllib.parse.quote(slug)) if slug else url_by_name.get(p["name"], template["meta"]["parks_category"]["url"])
        parks.append({"rank": p["rank"], "name": p["name"], "score": float(p["score"]),
                      "previous_rank": p.get("previous_rank"), "slug": slug, "genrank_url": url})

    now = datetime.datetime.now(KST).isoformat(timespec="seconds")
    meta = dict(template["meta"])
    meta.update({
        "week_start": week_start,
        "week_label": week_label or template["meta"]["week_label"],
        "edition_date": week_start,
        "measured_on": week_start,
        "methodology_version": rk.get("methodology_version") or template["meta"]["methodology_version"],
        "previous_week_start": rk.get("previous_week"),
        "api_fetched_at": now,
        "retrieved_method": "GenRank.com API v2",
        "surfaces": surfaces_out or template["meta"]["surfaces"],
        "api_run_status": (runs.get("runs") or [{}])[0].get("status") if runs.get("runs") else None,
        "total_brands": rk.get("total") or template["meta"]["category"].get("brands"),
    })
    mw = mx.get("window") or {}
    if mw.get("from_week") and mw.get("to_week"):
        meta["matrix_window"] = {"from_week": week_label_for(mw["from_week"]), "to_week": week_label_for(mw["to_week"]),
                                  "from_date": mw["from_week"], "to_date": mw["to_week"],
                                  "trials_per_surface": (mx.get("rows") or [{}])[0].get("total", {}).get("trials", 120) // max(1, len(surfaces_out)) or 20}
    if gr_win.get("from_week") and gr_win.get("to_week"):
        meta["graph_window"] = {"from_date": gr_win["from_week"], "to_date": gr_win["to_week"], "weeks": gr_win.get("weeks", 4)}
    meta["category"] = dict(template["meta"]["category"])
    meta["category"]["brands"] = rk.get("total") or meta["category"].get("brands")
    return {"meta": meta, "mountains": mountains, "questions": questions, "parks": parks}


def load_template(template_path):
    with open(template_path, "r", encoding="utf-8") as f:
        return json.load(f)


def refresh(template_path, out_path=None):
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    tpl = load_template(template_path)
    snap = build_snapshot(key, tpl)
    out_path = out_path or template_path
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=1)
    return snap
