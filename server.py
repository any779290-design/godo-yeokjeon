#!/usr/bin/env python3
"""고도역전 로컬/프로덕션 서버 (Flask).

- dist/ 정적 사이트를 그대로 서빙합니다(SSG 결과물).
- /api/status           : API 키 설정 여부·스냅샷 상태
- /api/live/snapshot    : 서버에서 GENRANK_API_KEY 로 GenRank API v2를 읽어 스냅샷 형식으로 반환(10분 캐시)
- 키는 환경변수에서만 읽고 화면·응답·로그에 값이 나가지 않습니다.

실행:
  pip install -r requirements.txt
  GENRANK_API_KEY=grk_... python3 server.py           # http://127.0.0.1:8787
  (키 없이 실행해도 됩니다 — 검증된 스냅샷으로 화면이 열리고, '실시간'만 꺼집니다)
"""
import json
import os
import time
from pathlib import Path

from flask import Flask, Response, abort, jsonify, send_from_directory

import genrank_api

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
SNAPSHOT = ROOT / "data" / "snapshot.json"
CACHE_TTL = 600  # 초

app = Flask(__name__, static_folder=None)
_cache = {"ts": 0.0, "snap": None}


def _snapshot_meta():
    try:
        snap = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
        m = snap.get("meta", {})
        return {"week_label": m.get("week_label"), "week_start": m.get("week_start"),
                "edition_date": m.get("edition_date"), "methodology_version": m.get("methodology_version"),
                "retrieved_at": m.get("retrieved_at"), "api_fetched_at": m.get("api_fetched_at")}
    except Exception:
        return {}


@app.get("/api/status")
def api_status():
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    return jsonify({"ok": True, "api_configured": bool(key), "snapshot": _snapshot_meta()})


@app.get("/api/live/snapshot")
def api_live_snapshot():
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if not key:
        return jsonify({"ok": False, "code": "NO_API_KEY",
                        "error": "서버에 GENRANK_API_KEY가 설정되지 않았습니다. 검증된 스냅샷(2026-52주)을 보여 줍니다."}), 503
    now = time.time()
    if _cache["snap"] and now - _cache["ts"] < CACHE_TTL:
        return jsonify(_cache["snap"])
    try:
        tpl = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
        snap = genrank_api.build_snapshot(key, tpl)
    except genrank_api.GenRankError as ex:
        return jsonify({"ok": False, "code": "GENRANK_API_ERROR", "error": str(ex)}), 502
    _cache.update(ts=now, snap=snap)
    return jsonify(snap)


@app.get("/")
def index():
    # Flask로 열었을 때만 'GenRank API에서 다시 읽기' 버튼이 살아나도록 표시를 넣습니다.
    html_text = (DIST / "index.html").read_text(encoding="utf-8")
    html_text = html_text.replace("</body>", "<script>window.__GODO_API__=true;</script></body>")
    return Response(html_text, mimetype="text/html")


@app.get("/<path:path>")
def static_files(path):
    if path.startswith("api/"):
        abort(404)
    target = (DIST / path).resolve()
    try:
        target.relative_to(DIST.resolve())
    except ValueError:
        abort(404)
    if target.is_dir():
        target = target / "index.html"
    if not target.exists():
        return send_from_directory(DIST, "index.html"), 404
    return send_from_directory(DIST, str(target.relative_to(DIST.resolve())))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8787"))
    app.run(host="127.0.0.1", port=port, debug=False)
