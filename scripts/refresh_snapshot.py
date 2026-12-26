#!/usr/bin/env python3
"""GenRank API v2로 data/snapshot.json을 새 측정 주에 맞춰 갱신하고 dist/를 다시 빌드합니다.

사용:
  export GENRANK_API_KEY=...            # 환경변수로만 (https://www.genrank.com/api-key)
  python3 scripts/refresh_snapshot.py            # 스냅샷 갱신 + 빌드 (dist/ → docs/ 미러)
  python3 scripts/refresh_snapshot.py --no-build # 스냅샷만 갱신

갱신 경로(genrank_api.py): rankings · matrix · history · questions · graph · parks/rankings · runs
질문별 1~3위는 GenRank.com 질문 페이지에서 확인해 data/question_top3.json의 "<week_start>" 에 적습니다.
주간 절차: refresh_snapshot.py → make_og_pages.py → src/build.py → verify_site.py → docs/ 커밋·푸시
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import genrank_api  # noqa: E402


def main():
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if not key:
        print("GENRANK_API_KEY 환경변수가 없습니다. https://www.genrank.com/api-key 에서 무료 발급 후 설정하세요.")
        sys.exit(2)
    tpl_path = ROOT / "data" / "snapshot.json"
    tpl = genrank_api.load_template(tpl_path)
    snap = genrank_api.build_snapshot(key, tpl)
    out = Path(os.environ.get("SNAPSHOT_OUT", str(tpl_path)))
    import json
    out.write_text(json.dumps(snap, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"snapshot written: {out} · week {snap['meta'].get('week_start')} · fetched {snap['meta'].get('api_fetched_at')}")
    print(f"  top3: {[ (m['name'], m['rank'], m['score']) for m in snap['mountains'][:3] ]}")
    if "--no-build" in sys.argv:
        return
    env = dict(os.environ)
    subprocess.run([sys.executable, str(ROOT / "src" / "build.py")], check=True, env=env)


if __name__ == "__main__":
    main()
