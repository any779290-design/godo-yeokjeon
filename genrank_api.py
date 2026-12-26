"""GenRank.com API v2로 고도역전 스냅샷을 다시 만드는 모듈.

- 키는 환경변수 GENRANK_API_KEY 에서만 읽습니다(저장소·화면에 노출하지 않음).
- 쓰는 API 경로(모두 GET, base https://www.genrank.com/api/v2):
    /categories/places-travel-mountains/rankings?language=ko&limit=50
    /categories/places-travel-mountains/matrix?language=ko&limit=15
    /categories/places-travel-mountains/history?language=ko&weeks=9&top=13
    /categories/places-travel-mountains/questions?language=ko&limit=50
    /categories/places-travel-parks/rankings?language=ko&limit=50
    /runs?language=ko&weeks=1
    /models?language=ko            (선택: 가중치 확인)
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request
import datetime

API_BASE = "https://www.genrank.com/api/v2"
MOUNTAINS = "places-travel-mountains"
PARKS = "places-travel-parks"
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


def build_snapshot(key, template):
    """API v2 응답을 고도역전 스냅샷 구조로 합칩니다. 해발고도는 template(검증된 값)에서 가져옵니다."""
    if not key:
        raise GenRankError("GENRANK_API_KEY 가 없습니다. https://www.genrank.com/api-key 에서 발급하세요.")
    tpl_by_name = {m["name"]: m for m in template["mountains"]}

    rk = get(f"/categories/{MOUNTAINS}/rankings", {"language": "ko", "limit": 50}, key)
    mx = get(f"/categories/{MOUNTAINS}/matrix", {"language": "ko", "limit": 15}, key)
    hs = get(f"/categories/{MOUNTAINS}/history", {"language": "ko", "weeks": 9, "top": 13}, key)
    qs = get(f"/categories/{MOUNTAINS}/questions", {"language": "ko", "limit": 50}, key)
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
        if t.get("comention_4w"):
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
        qq["top3"] = list(q["top3"]) if same_week else []
        questions.append(qq)

    url_by_name = {p["name"]: p["genrank_url"] for p in template["parks"]}
    parks = [{"rank": p["rank"], "name": p["name"], "score": float(p["score"]),
              "genrank_url": url_by_name.get(p["name"], template["meta"]["parks_category"]["url"])}
             for p in pk.get("rankings", [])[:5]]

    now = datetime.datetime.now(KST).isoformat(timespec="seconds")
    week_start = rk.get("week_start")
    meta = dict(template["meta"])
    new_label = week_start or ""
    try:  # 새 측정 주가 오면 ISO 주 번호(예: 2026-53)로 표기
        y, wk = datetime.date.fromisoformat(week_start).isocalendar()[:2]
        new_label = f"{y}-{wk:02d}"
    except Exception:
        pass
    meta.update({
        "week_start": week_start,
        "week_label": template["meta"]["week_label"] if same_week else new_label,
        "edition_date": week_start,
        "methodology_version": rk.get("methodology_version") or template["meta"]["methodology_version"],
        "previous_week_start": rk.get("previous_week"),
        "api_fetched_at": now,
        "retrieved_method": "GenRank.com API v2",
        "surfaces": surfaces_out or template["meta"]["surfaces"],
        "api_run_status": (runs.get("runs") or [{}])[0].get("status") if runs.get("runs") else None,
    })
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
