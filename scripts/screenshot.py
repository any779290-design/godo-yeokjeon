#!/usr/bin/env python3
"""로컬 서버(기본 http://127.0.0.1:8787)를 Playwright 헤드리스로 열어 검수용 스크린샷과 콘솔 오류를 기록합니다.

사용:
  LD_LIBRARY_PATH=/workspace/.cache/render/root/usr/lib/x86_64-linux-gnu python3 scripts/screenshot.py
  (CDP/외부망 불필요. 결과: review/*.png, review/console.json)
"""
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "review"
OUT.mkdir(exist_ok=True)
BASE = os.environ.get("BASE", "http://127.0.0.1:8787")
DL = os.environ.get("DL", str(ROOT.parent.parent.parent / "downloads" / "genrank-2026"))


def attach_console(page, bucket):
    page.on("console", lambda msg: bucket.append({"type": msg.type, "text": msg.text}) if msg.type in ("error", "warning") else None)
    page.on("pageerror", lambda err: bucket.append({"type": "pageerror", "text": str(err)}))
    page.on("requestfailed", lambda req: bucket.append({"type": "requestfailed", "text": req.url + " " + str(req.failure)}))


def main():
    os.makedirs(DL, exist_ok=True)
    report = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--force-color-profile=srgb"])
        # ---------------- desktop
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, locale="ko-KR")
        page = ctx.new_page()
        logs = []
        attach_console(page, logs)
        page.goto(BASE + "/", wait_until="networkidle")
        page.wait_for_timeout(900)
        page.screenshot(path=str(OUT / "desktop_hero.png"))
        page.screenshot(path=str(OUT / "desktop_full.png"), full_page=True)
        page.set_viewport_size({"width": 1440, "height": 1180}); page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / "desktop_hero_tall.png"))
        page.set_viewport_size({"width": 1440, "height": 900}); page.wait_for_timeout(400)
        # scroll to board
        page.locator("#board").scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT / "desktop_board.png"))
        # toggle to elevation (click through the page's own handler after scrolling the board into view)
        page.evaluate("document.querySelector('.seg button[data-mode=\"elev\"]').click()")
        page.wait_for_timeout(1200)
        page.evaluate("document.getElementById('board').scrollIntoView()")
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "desktop_toggle_elev.png"))
        page.evaluate("document.querySelector('.ridge-block').scrollIntoView()")
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "desktop_toggle_ridge.png"))
        page.evaluate("document.getElementById('board').scrollIntoView()")
        elems = page.eval_on_selector_all("#board .row", "els => els.filter(e=>e.style.display!=='none').slice(0,30).map(e=>[e.querySelector('.nm').textContent, e.querySelector('.rk').textContent.trim(), e.querySelector('.val b').textContent, e.querySelector('.delta b').textContent])")
        report["elev_rows_top"] = elems[:6]
        report["elev_row_achasan"] = [r for r in elems if r[0] == "아차산"]
        # back to AI, pick Claude filter
        page.evaluate("document.querySelector('.seg button[data-mode=\"ai\"]').click()")
        page.wait_for_timeout(900)
        page.evaluate("document.querySelector('.ais button[data-ai=\"claude\"]').click()")
        page.wait_for_timeout(1000)
        page.evaluate("document.getElementById('board').scrollIntoView()")
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "desktop_claude.png"))
        report["claude_rows_top"] = page.eval_on_selector_all("#board .row", "els => els.filter(e=>e.style.display!=='none').slice(0,5).map(e=>[e.querySelector('.nm').textContent, e.querySelector('.rk').textContent.trim(), e.querySelector('.val b').textContent])")
        page.click('.ais button[data-ai=""]')
        page.wait_for_timeout(700)
        # select mountain from board
        page.click('#board .row[data-name="한라산"]')
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / "desktop_halla.png"))
        report["detail_halla"] = page.inner_text("#detailBody")[:400]
        # matrix & questions & parks screenshots
        page.locator("#matrix").scroll_into_view_if_needed(); page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "desktop_matrix.png"))
        page.locator("#questions").scroll_into_view_if_needed(); page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "desktop_questions.png"))
        page.screenshot(path=str(OUT / "desktop_questions_full.png"), full_page=True)
        # search test
        page.fill("#search", "아차산"); page.press("#search", "Enter"); page.wait_for_timeout(500)
        report["toast_search"] = page.inner_text("#toast")
        page.fill("#search", "없는산"); page.press("#search", "Enter"); page.wait_for_timeout(300)
        report["toast_search_miss"] = page.inner_text("#toast")
        # downloads: share image, ics
        try:
            with page.expect_download(timeout=8000) as d:
                page.click("#shareBtn")
            path = d.value.path(); (OUT / "share_test.png").write_bytes(Path(path).read_bytes())
            report["share_download"] = d.value.suggested_filename
            page.wait_for_timeout(300)
            page.screenshot(path=str(OUT / "desktop_after_share.png"))
        except Exception as ex:  # noqa: BLE001
            report["share_download_error"] = str(ex)
        try:
            with page.expect_download(timeout=6000) as d:
                page.click("#icsBtn")
            (OUT / "ics_test.ics").write_bytes(Path(d.value.path()).read_bytes())
            report["ics_download"] = d.value.suggested_filename
        except Exception as ex:  # noqa: BLE001
            report["ics_download_error"] = str(ex)
        # sub pages
        from urllib.parse import quote
        for rel in ["m/아차산/", "c/places-travel-mountains/", "q/mountain-trails-beginners-ko/"]:
            url = BASE + "/" + "/".join(quote(seg) for seg in rel.split("/"))
            page.goto(url, wait_until="networkidle")
            page.wait_for_timeout(300)
            safe = rel.strip("/").replace("/", "_")
            page.screenshot(path=str(OUT / f"page_{safe}.png"), full_page=True)
        # og image 1200x630 from index hero
        p2 = ctx.new_page(); logs2 = []; attach_console(p2, logs2)
        p2.set_viewport_size({"width": 1200, "height": 630})
        p2.goto(BASE + "/", wait_until="networkidle"); p2.wait_for_timeout(900)
        p2.screenshot(path=str(ROOT / "dist" / "assets" / "og.png"))
        report["desktop_console"] = logs + logs2
        ctx.close()

        # ---------------- mobile 390x844 @2x
        m = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        mp = m.new_page(); mlogs = []; attach_console(mp, mlogs)
        mp.goto(BASE + "/", wait_until="networkidle"); mp.wait_for_timeout(900)
        mp.screenshot(path=str(OUT / "mobile_hero.png"))
        mp.screenshot(path=str(OUT / "mobile_full.png"), full_page=True)
        mp.locator("#board").scroll_into_view_if_needed(); mp.wait_for_timeout(400)
        mp.screenshot(path=str(OUT / "mobile_board.png"))
        mp.evaluate("document.querySelector('.seg button[data-mode=\"elev\"]').click()"); mp.wait_for_timeout(1200)
        mp.evaluate("document.getElementById('board').scrollIntoView()"); mp.wait_for_timeout(300)
        mp.screenshot(path=str(OUT / "mobile_toggle_elev.png"))
        mp.evaluate("document.querySelector('.seg button[data-mode=\"ai\"]').click()"); mp.wait_for_timeout(900)
        mp.locator('#board .row[data-name="아차산"]').scroll_into_view_if_needed(); mp.wait_for_timeout(200)
        mp.tap('#board .row[data-name="아차산"]'); mp.wait_for_timeout(600)
        mp.screenshot(path=str(OUT / "mobile_sheet.png"))
        mp.evaluate("document.querySelector('#sheet').close()")
        mp.wait_for_timeout(200)
        mp.locator("#matrix").scroll_into_view_if_needed(); mp.wait_for_timeout(300)
        mp.screenshot(path=str(OUT / "mobile_matrix.png"))
        mp.locator("#questions").scroll_into_view_if_needed(); mp.wait_for_timeout(300)
        mp.screenshot(path=str(OUT / "mobile_questions.png"))
        # overflow check
        report["mobile_overflow"] = mp.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
        report["mobile_console"] = mlogs
        m.close()
        browser.close()

    # copy the deliverable screenshots
    import shutil
    shutil.copy(OUT / "desktop_hero_tall.png", Path(DL) / "godo_yeokjeon_desktop.png")
    shutil.copy(OUT / "mobile_hero.png", Path(DL) / "godo_yeokjeon_mobile.png")
    shutil.copy(OUT / "desktop_toggle_elev.png", Path(DL) / "godo_yeokjeon_toggle.png")
    (OUT / "console.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1)[:4000])


if __name__ == "__main__":
    main()
