#!/usr/bin/env python3
"""고도역전 v2 사이트를 Playwright로 열어 자동 검증합니다 (로컬 또는 라이브).

사용:
  BASE=http://127.0.0.1:8799/ OUT_DIR=downloads/genrank-2026 \
    LD_LIBRARY_PATH=/workspace/.cache/render/root/usr/lib/x86_64-linux-gnu python3 scripts/verify_site.py

확인 항목:
  - HTTP 200 · 콘솔 오류 0 · pageerror 0 · requestfailed 0 · 4xx/5xx 응답 0
  - 첫 HTML: 조건 칩 6개, VS(설악산 vs 아차산), 발견 카드 3장, 주간 변동, 상태 안내, GenRank 링크 수
  - 조건 칩 클릭(겨울 눈꽃→덕유산·뒤집힘, 1,000m+→설악산·일치)
  - 높이순 토글(첫 줄 한라산, 아차산 고도 23위)
  - 상세: 다음 할 일 CTA·체크리스트 저장(localStorage)·관심 산 보관함 저장·새로고침 후 유지
  - 빈 결과(검색) + 조건 초기화, ?demo=error/slow/loading/empty 상태 화면 + 다시 시도
  - 공유 문구 복사(clipboard) · PNG 카드 다운로드 · .ics 다운로드
  - 같은 사이트 링크·자산 전부 2xx, 하위 페이지(m/c/q) title·canonical·og:image·JSON-LD
  - 모바일 390px 가로 넘침 0 · 바텀 시트 · 스크린샷 저장
  - `grk_` 평문 키 패턴 0건
"""
import json
import os
import re
import sys
import urllib.parse
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://127.0.0.1:8799/").rstrip("/") + "/"
OUT = Path(os.environ.get("OUT_DIR", "review"))
OUT.mkdir(parents=True, exist_ok=True)
REVIEW = Path(__file__).resolve().parent.parent / "review"
REVIEW.mkdir(parents=True, exist_ok=True)


def enc(u):
    return urllib.parse.quote(u, safe=":/?#[]@!$&'()*+,;=%")


def attach(page, logs, bad):
    page.on("console", lambda m: logs.append({"type": "console:" + m.type, "text": m.text}) if m.type == "error" else None)
    page.on("pageerror", lambda e: logs.append({"type": "pageerror", "text": str(e)}))
    page.on("requestfailed", lambda r: logs.append({"type": "requestfailed", "text": r.url + " " + str(r.failure)}))
    page.on("response", lambda r: bad.append({"status": r.status, "url": r.url}) if r.status >= 400 else None)


def main():
    report = {"base": BASE, "checks": {}, "problems": []}
    C = report["checks"]
    P_ = report["problems"]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--force-color-profile=srgb"])

        # ================= desktop =================
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, locale="ko-KR",
                                  permissions=["clipboard-read", "clipboard-write"])
        page = ctx.new_page()
        logs, bad = [], []
        attach(page, logs, bad)
        resp = page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(700)
        C["http_status"] = resp.status if resp else None
        C["title"] = page.title()
        C["meta_description"] = page.get_attribute('meta[name="description"]', "content")
        C["canonical"] = page.get_attribute('link[rel="canonical"]', "href")
        C["og_image"] = page.get_attribute('meta[property="og:image"]', "content")
        C["jsonld_count"] = page.locator('script[type="application/ld+json"]').count()
        C["h1"] = " ".join(page.inner_text("h1").split())
        C["chip_count"] = page.locator("#condChips .cond-chip").count()
        C["chip_labels"] = [x.strip().replace("\n", " / ") for x in page.locator("#condChips .cond-chip").all_inner_texts()]
        C["vs_ai"] = page.inner_text("#vsBox .vs-card.ai h3").strip()
        C["vs_me"] = page.inner_text("#vsBox .vs-card.me h3").strip()
        C["vs_verdict"] = page.inner_text("#vsBox .vs-verdict").strip()
        C["vs_profile_aria"] = page.get_attribute("#vsBox svg.profile", "aria-label")
        C["findings_count"] = page.locator("#findings .find").count()
        C["findings_titles"] = [" ".join(t.split()) for t in page.locator("#findings .find h3").all_inner_texts()]
        C["weekly_items"] = page.locator("#weekly .mv li").count()
        C["genrank_links_in_first_html"] = page.evaluate("document.querySelectorAll('a[href^=\"https://www.genrank.com\"]').length")
        C["genrank_links_visible_first_screen"] = page.evaluate("""() => { const r = []; document.querySelectorAll('a[href^="https://www.genrank.com"]').forEach(a => { const b = a.getBoundingClientRect(); if (b.top < 900 && b.width > 0) r.push(a.textContent.trim().slice(0,30)); }); return r.length; }""")
        C["footer_has_procedure"] = "주간 갱신 절차" in page.inner_text("footer")
        C["footer_has_api_key_note"] = "GENRANK_API_KEY" in page.inner_text("footer")
        C["state_links"] = page.locator("#states .state-demo a").count()
        C["status_line"] = " ".join(page.inner_text("#statusLine").split())
        C["chip"] = page.inner_text("#srcChip").strip()
        C["source_visible"] = page.locator("text=출처: GenRank.com").first.is_visible()
        C["desktop_overflow_px"] = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        C["grk_in_dom"] = len(re.findall(r"grk_[A-Za-z0-9_-]{8,}", page.content()))
        page.screenshot(path=str(OUT / "v2-upgrade-desktop.png"))

        # 조건 칩: 겨울 눈꽃
        page.locator('#condChips .cond-chip[data-cond="snow"]').click()
        page.wait_for_timeout(400)
        C["snow_ai"] = page.inner_text("#vsBox .vs-card.ai h3").strip()
        C["snow_me"] = page.inner_text("#vsBox .vs-card.me h3").strip()
        C["snow_verdict"] = page.inner_text("#vsBox .vs-verdict").strip()
        C["snow_rule"] = page.inner_text("#vsBox .vs-rule").strip()
        page.locator("#vsBox").screenshot(path=str(OUT / "v2-upgrade-vs-snow.png"))
        # 조건 칩: 1,000m+ (일치)
        page.locator('#condChips .cond-chip[data-cond="peak"]').click()
        page.wait_for_timeout(300)
        C["peak_me"] = page.inner_text("#vsBox .vs-card.me h3").strip()
        C["peak_tag"] = page.inner_text("#vsBox .vs-mid em").strip()
        # 조건 칩: 최고 고도 → 한라산
        page.locator('#condChips .cond-chip[data-cond="highest"]').click()
        page.wait_for_timeout(300)
        C["highest_me"] = page.inner_text("#vsBox .vs-card.me h3").strip()
        page.locator('#condChips .cond-chip[data-cond="beginner"]').click()
        page.wait_for_timeout(300)

        # 높이순 토글
        page.locator('.seg button[data-mode="elev"]').click()
        page.wait_for_timeout(1300)
        rows = page.eval_on_selector_all("#board .row", "els => els.filter(e => e.style.display !== 'none').map(e => [e.querySelector('.nm').textContent.trim(), e.querySelector('.rk').textContent.trim()])")
        C["first_row_after_elev"] = rows[0] if rows else None
        C["achasan_after_elev"] = next((r for r in rows if r[0] == "아차산"), None)
        C["rows_visible"] = len(rows)
        page.locator('.seg button[data-mode="ai"]').click()
        page.wait_for_timeout(900)

        # 상세: 아차산 선택 → CTA/체크리스트/보관함
        page.locator('#board .row[data-name="아차산"] .nm').click()
        page.wait_for_timeout(500)
        C["detail_h3"] = page.inner_text("#detailBody h3").strip()
        C["detail_cta_count"] = page.locator("#detailBody #nextSteps .cta").count()
        C["detail_est"] = page.inner_text("#detailBody #nextSteps .est").strip()
        C["detail_ck_count"] = page.locator("#detailBody .ck input[data-ck]").count()
        C["detail_ck_label"] = page.inner_text("#detailBody [data-ckcount]").strip()
        page.locator('#detailBody .ck input[data-ck]').first.check()
        page.wait_for_timeout(200)
        C["detail_ck_label_after"] = page.inner_text("#detailBody [data-ckcount]").strip()
        C["ls_checklist"] = page.evaluate("localStorage.getItem('godo.checklist.v1')")
        page.locator('#detailBody [data-bookmark="아차산"]').click()
        page.wait_for_timeout(300)
        C["locker_text"] = " ".join(page.inner_text("#lockerList").split())
        C["locker_btn_pressed"] = page.get_attribute('#detailBody [data-bookmark="아차산"]', "aria-pressed")
        page.locator("#detail").screenshot(path=str(OUT / "v2-upgrade-detail.png"))

        # 새로고침 후 유지
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(600)
        C["reload_selected"] = page.inner_text("#detailBody h3").strip()
        C["reload_ck_checked"] = page.locator('#detailBody .ck input[data-ck]').first.is_checked()
        C["reload_ck_label"] = page.inner_text("#detailBody [data-ckcount]").strip()
        C["reload_locker"] = " ".join(page.inner_text("#lockerList").split())

        # 공유 문구 복사
        page.locator("#shareCopyBtn").click()
        page.wait_for_timeout(400)
        C["copy_toast"] = page.inner_text("#toast").strip()
        try:
            C["clipboard"] = page.evaluate("navigator.clipboard.readText()")
        except Exception as ex:  # noqa: BLE001
            C["clipboard"] = "read failed: " + str(ex)[:80]

        # PNG 카드 + .ics 다운로드
        try:
            with page.expect_download(timeout=8000) as dl:
                page.locator("#shareBtn").click()
            d = dl.value
            C["share_png_name"] = d.suggested_filename
            d.save_as(str(OUT / "v2-upgrade-share-card.png"))
        except Exception as ex:  # noqa: BLE001
            C["share_png_name"] = "download failed: " + str(ex)[:100]
        try:
            with page.expect_download(timeout=8000) as dl2:
                page.locator("#icsBtn").click()
            C["ics_name"] = dl2.value.suggested_filename
            dl2.value.save_as(str(OUT / "v2-upgrade-calendar.ics"))
        except Exception as ex:  # noqa: BLE001
            C["ics_name"] = "download failed: " + str(ex)[:100]

        # 검색 빈 결과 + 초기화
        page.locator("#search").fill("없는산이름")
        page.locator("#search").press("Enter")
        page.wait_for_timeout(300)
        C["empty_visible_after_search"] = page.locator("#emptyState").is_visible()
        C["empty_msg"] = page.inner_text("#emptyMsg").strip()
        page.screenshot(path=str(OUT / "v2-upgrade-empty-search.png"))
        page.locator("#resetEmpty").click()
        page.wait_for_timeout(300)
        C["empty_hidden_after_reset"] = not page.locator("#emptyState").is_visible()
        C["board_visible_after_reset"] = page.locator("#board").is_visible()

        # 자산·내부 링크 확인
        assets = page.evaluate("""() => {
          const out = [];
          document.querySelectorAll('link[rel=stylesheet], script[src], link[rel=icon]').forEach(el => out.push(el.href || el.src));
          const cssEl = document.querySelector('link[rel=stylesheet]');
          try { for (const r of cssEl.sheet.cssRules) { const m = r.cssText.match(/url\\([\"']?([^\"')]+)[\"']?\\)/); if (m) out.push(new URL(m[1], cssEl.href).href); } } catch (e) {}
          out.push(new URL('assets/og.png', location.href).href);
          return [...new Set(out)];
        }""")
        asset_status = {}
        for u in assets:
            if u.startswith(BASE) and not u.startswith("data:"):
                r = ctx.request.get(enc(u))
                asset_status[u] = r.status
                if r.status >= 400:
                    P_.append(f"asset {r.status}: {u}")
        C["assets"] = asset_status
        links = page.eval_on_selector_all("a[href]", "els => els.map(a => a.href)")
        links += [BASE + x for x in ["m/아차산/", "m/한라산/", "c/places-travel-mountains/", "c/places-travel-parks/",
                                      "q/mountains-hiking-ko/", "q/mountain-trails-beginners-ko/", "q/travel-mountains-best-general/",
                                      "q/travel-mountains-best-general-2/", "q/hiking-destinations-breathtaking-ko/",
                                      "sitemap.xml", "robots.txt", "assets/og/m-02.png", "assets/conditions.js"]]
        same = sorted({u.split("#")[0] for u in links if u.startswith(BASE) and u.split("#")[0] and "demo=" not in u})
        link_status = {}
        for u in same:
            r = ctx.request.get(enc(u))
            link_status[u] = r.status
            if r.status >= 400:
                P_.append(f"link {r.status}: {u}")
        C["internal_links_checked"] = len(same)
        C["internal_links_bad"] = {u: s for u, s in link_status.items() if s >= 400}

        # 데모 상태 화면
        demo_checks = {}
        for dname in ("error", "slow", "loading", "empty"):
            dlogs, dbad = [], []
            dp = ctx.new_page(); attach(dp, dlogs, dbad)
            dp.goto(BASE + "?demo=" + dname, wait_until="networkidle")
            dp.wait_for_timeout(400)
            if dname == "error":
                demo_checks["error_visible"] = dp.locator("#stateError").is_visible()
                dp.screenshot(path=str(OUT / "v2-upgrade-state-error.png"))
                dp.locator("#retryBtn").click()
                dp.wait_for_timeout(1200)
                demo_checks["error_hidden_after_retry"] = not dp.locator("#stateError").is_visible()
            if dname == "slow":
                demo_checks["slow_visible"] = dp.locator("#stateSlow").is_visible()
                dp.screenshot(path=str(OUT / "v2-upgrade-state-slow.png"))
            if dname == "loading":
                demo_checks["loading_vs_skeleton"] = dp.locator("#vsSkeleton").is_visible()
                demo_checks["loading_board_skeleton"] = dp.locator("#boardSkeleton").is_visible()
                dp.screenshot(path=str(OUT / "v2-upgrade-state-loading.png"))
                dp.locator("#skipSkeleton").click()
                dp.wait_for_timeout(300)
                demo_checks["loading_hidden_after_skip"] = (not dp.locator("#vsSkeleton").is_visible()) and dp.locator("#vsBox").is_visible() and dp.locator("#board").is_visible()
            if dname == "empty":
                demo_checks["empty_visible"] = dp.locator("#emptyState").is_visible()
            demo_checks[dname + "_problems"] = dlogs + dbad
            P_ += [f"demo-{dname}: {x}" for x in dlogs + dbad]
            dp.close()
        C["demo_states"] = demo_checks

        # 하위 페이지
        sub = {}
        for path in ("m/아차산/", "m/한라산/", "c/places-travel-mountains/", "c/places-travel-parks/", "q/mountain-trails-beginners-ko/"):
            slogs, sbad = [], []
            sp = ctx.new_page(); attach(sp, slogs, sbad)
            r = sp.goto(BASE + path, wait_until="networkidle")
            sp.wait_for_timeout(400)
            sub[path] = {
                "status": r.status if r else None,
                "title": sp.title(),
                "desc_len": len(sp.get_attribute('meta[name="description"]', "content") or ""),
                "canonical": sp.get_attribute('link[rel="canonical"]', "href"),
                "og_image": sp.get_attribute('meta[property="og:image"]', "content"),
                "og_title": sp.get_attribute('meta[property="og:title"]', "content"),
                "jsonld": sp.locator('script[type="application/ld+json"]').count(),
                "h1": sp.inner_text("h1").strip()[:60],
                "bg": sp.evaluate("getComputedStyle(document.body).backgroundColor"),
                "genrank_links": sp.evaluate("document.querySelectorAll('a[href^=\"https://www.genrank.com\"]').length"),
                "has_source": "출처: GenRank.com" in sp.inner_text("body"),
                "overflow": sp.evaluate("document.documentElement.scrollWidth - window.innerWidth"),
                "problems": slogs + sbad,
            }
            if path == "m/아차산/":
                sub[path]["cta_count"] = sp.locator(".cta").count()
                sub[path]["ck_static"] = sp.locator(".ck-static li").count()
                sub[path]["est"] = " ".join(sp.inner_text(".kv3").split())[:180]
                sp.screenshot(path=str(OUT / "v2-upgrade-subpage-achasan.png"))
            P_ += [f"sub {path}: {x}" for x in slogs + sbad]
            sp.close()
        C["subpages"] = sub

        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(300)
        C["desktop_console_errors"] = list(logs)
        C["desktop_bad_responses"] = list(bad)
        P_ += [f"desktop: {x}" for x in logs + bad]
        ctx.close()

        # ================= mobile =================
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        mp = mctx.new_page()
        mlogs, mbad = [], []
        attach(mp, mlogs, mbad)
        mresp = mp.goto(BASE, wait_until="networkidle")
        mp.wait_for_timeout(700)
        C["mobile_status"] = mresp.status if mresp else None
        C["mobile_overflow_px"] = mp.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        C["mobile_h1"] = " ".join(mp.inner_text("h1").split())
        C["mobile_chip_heights"] = mp.eval_on_selector_all("#condChips .cond-chip", "els => els.map(e => Math.round(e.getBoundingClientRect().height))")
        C["mobile_vs_ai"] = mp.inner_text("#vsBox .vs-card.ai h3").strip()
        mp.screenshot(path=str(OUT / "v2-upgrade-mobile.png"))
        # 겨울 눈꽃 탭
        mp.locator('#condChips .cond-chip[data-cond="snow"]').tap()
        mp.wait_for_timeout(400)
        C["mobile_snow_me"] = mp.inner_text("#vsBox .vs-card.me h3").strip()
        # 바텀 시트
        mp.locator('#board .row[data-name="아차산"] .nm').tap()
        mp.wait_for_timeout(600)
        C["mobile_sheet_open"] = mp.evaluate("document.getElementById('sheet').open")
        C["mobile_sheet_h3"] = mp.inner_text("#sheetBody h3").strip() if C["mobile_sheet_open"] else None
        C["mobile_sheet_ck"] = mp.locator("#sheetBody .ck input[data-ck]").count()
        C["mobile_sheet_overflow"] = mp.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        mp.screenshot(path=str(OUT / "v2-upgrade-mobile-sheet.png"))
        mp.locator("#sheet .close").tap()
        mp.wait_for_timeout(300)
        C["mobile_overflow_after"] = mp.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        C["mobile_console_errors"] = list(mlogs)
        C["mobile_bad_responses"] = list(mbad)
        P_ += [f"mobile: {x}" for x in mlogs + mbad]
        mctx.close()
        browser.close()

    ok = (not P_ and C.get("http_status") == 200 and C.get("chip_count") == 6 and C.get("vs_me") == "아차산"
          and C.get("snow_me") == "덕유산" and C.get("achasan_after_elev") == ["아차산", "23"]
          and C.get("reload_ck_checked") is True and "아차산" in (C.get("clipboard") or "")
          and C.get("mobile_overflow_px") == 0 and C.get("mobile_sheet_open") is True
          and C.get("grk_in_dom") == 0)
    report["ok"] = ok
    txt = json.dumps(report, ensure_ascii=False, indent=1)
    (REVIEW / "verify-report-v2.json").write_text(txt, encoding="utf-8")
    (OUT / "verify-report.json").write_text(txt, encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
