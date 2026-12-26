#!/usr/bin/env python3
"""dist/index.html 첫 화면(히어로)을 1200×630으로 찍어 저장소 `assets/og.png`에 둡니다.

빌드(`src/build.py`)는 이 파일을 `dist/assets/og.png`로 복사합니다.
GitHub Actions 러너에는 Chromium이 없으므로 og 이미지는 저장소에 커밋해 두고 씁니다.

사용:
  LD_LIBRARY_PATH=/workspace/.cache/render/root/usr/lib/x86_64-linux-gnu python3 scripts/make_og.py
"""
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "og.png"


def main():
    index = (ROOT / "dist" / "index.html").resolve()
    if not index.exists():
        print("dist/index.html이 없습니다. 먼저 src/build.py를 실행하세요.", file=sys.stderr)
        sys.exit(2)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--force-color-profile=srgb"])
        ctx = browser.new_context(viewport={"width": 1200, "height": 630}, device_scale_factor=1, locale="ko-KR")
        page = ctx.new_page()
        page.goto(index.as_uri(), wait_until="load")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT))
        ctx.close()
        browser.close()
    print("og written:", OUT, f"{OUT.stat().st_size/1024:.0f} KB")


if __name__ == "__main__":
    main()
