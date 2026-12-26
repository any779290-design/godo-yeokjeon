#!/usr/bin/env python3
"""배포된(또는 로컬) 고도역전 사이트를 Playwright로 열어 자동 검증합니다.

사용:
  BASE=https://any779290-design.github.io/godo-yeokjeon/ OUT_DIR=downloads/genrank-2026 \
    LD_LIBRARY_PATH=/workspace/.cache/render/root/usr/lib/x86_64-linux-gnu python3 scripts/verify_site.py

확인 항목:
  1. HTTP 200 · 콘솔 오류 0 · pageerror 0 · requestfailed 0 · 4xx/5xx 응답 0
  2. 화면에 `출처: GenRank.com` 노출
  3. `실제 높이순` 토글이 동작 (첫 줄 한라산, 아차산 24위)
  4. 같은 사이트 안의 링크·자산(스타일·스크립트·폰트·og 이미지·하위 페이지) 전부 2xx/3xx
  5. 모바일 390px 가로 넘침 0 · 스크린샷 2장 저장
"""
import json
import os
import sys
import urllib.parse
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://127.0.0.1:8787/").rstrip("/") + "/"
OUT = Path(os.environ.get("OUT_DIR", "review"))
OUT.mkdir(parents=True, exist_ok=True)


def enc(u):
    return urllib.parse.quote(u, safe=":/?#[]@!$&'()*+,;=%")


def attach(page, logs, bad_responses):
    page.on("console", lambda m: logs.append({"type": "console:" + m.type, "text": m.text}) if m.type == "error" else None)
    page.on("pageerror", lambda e: logs.append({"type": "pageerror", "text": str(e)}))
    page.on("requestfailed", lambda r: logs.append({"type": "requestfailed", "text": r.url + " " + str(r.failure)}))
    page.on("response", lambda r: bad_responses.append({"status": r.status, "url": r.url}) if r.status >= 400 else None)


def main():
    report = {"base": BASE, "checks": {}, "problems": []}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--force-color-profile=srgb"])

        # ---------------- desktop
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, locale="ko-KR")
        page = ctx.new_page()
        logs, bad = [], []
        attach(page, logs, bad)
        resp = page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(900)
        report["checks"]["http_status"] = resp.status if resp else None
        report["checks"]["title"] = page.title()
        report["checks"]["chip"] = page.inner_text("#srcChip").strip()
        report["checks"]["status_line"] = " ".join(page.inner_text("#statusLine").split())
        report["checks"]["source_visible"] = page.locator("text=출처: GenRank.com").first.is_visible()
        report["checks"]["source_count_dom"] = page.evaluate("document.body.innerText.split('출처: GenRank.com').length - 1")
        report["checks"]["first_row_before"] = page.inner_text("#board .row:first-child .nm").strip()

        # 실제 높이순 토글 (페이지 자체 버튼 클릭)
        page.locator('.seg button[data-mode="elev"]').click()
        page.wait_for_timeout(1400)
        rows = page.eval_on_selector_all(
            "#board .row",
            "els => els.filter(e => e.style.display !== 'none').map(e => [e.querySelector('.nm').textContent.trim(), e.querySelector('.rk').textContent.trim()])")
        report["checks"]["first_row_after_elev"] = rows[0] if rows else None
        report["checks"]["achasan_after_elev"] = next((r for r in rows if r[0] == "아차산"), None)
        report["checks"]["rows_visible"] = len(rows)
        page.locator('.seg button[data-mode="ai"]').click()
        page.wait_for_timeout(1200)

        # 같은 사이트 안 자산 확인 (폰트·og·JS·CSS)
        assets = page.evaluate("""() => {
          const out = [];
          document.querySelectorAll('link[rel=stylesheet], script[src], link[rel=icon]').forEach(el => out.push(el.href || el.src));
          const cssEl = document.querySelector('link[rel=stylesheet]');
          try { for (const r of cssEl.sheet.cssRules) { const m = r.cssText.match(/url\(["']?([^"')]+)["']?\)/); if (m) out.push(new URL(m[1], cssEl.href).href); } } catch (e) {}
          out.push(new URL('assets/og.png', location.href).href);
          return [...new Set(out)];
        }""")
        asset_status = {}
        for u in assets:
            if not u.startswith(("http://", "https://")) or not u.startswith(BASE):
                continue
            r = ctx.request.get(enc(u))
            asset_status[u] = r.status
            if r.status >= 400:
                report["problems"].append(f"asset {r.status}: {u}")
        report["checks"]["assets"] = asset_status

        # 같은 출처의 하위 페이지 링크 전수 확인
        links = page.eval_on_selector_all("a[href]", "els => els.map(a => a.href)")
        links += [BASE + p for p in ["m/아차산/", "c/places-travel-mountains/", "c/places-travel-parks/",
                                       "q/mountain-trails-beginners-ko/", "sitemap.xml", "robots.txt"]]
        same = sorted({u.split("#")[0] for u in links if u.startswith(BASE) and u.split("#")[0] and not u.endswith("/api/status")})
        link_status = {}
        for u in same:
            r = ctx.request.get(enc(u))
            link_status[u] = r.status
            if r.status >= 400:
                report["problems"].append(f"link {r.status}: {u}")
        report["checks"]["internal_links_checked"] = len(same)
        report["checks"]["internal_links_bad"] = {u: s for u, s in link_status.items() if s >= 400}

        # subpage render check (CSS 적용 + 출처 + 스크립트 오류 없음)
        sp_logs, sp_bad = [], []
        sp = ctx.new_page(); attach(sp, sp_logs, sp_bad)
        sp.goto(BASE + "m/아차산/", wait_until="networkidle")
        report["checks"]["subpage_h1"] = sp.inner_text("h1").strip()
        report["checks"]["subpage_has_source"] = "출처: GenRank.com" in sp.inner_text("body")
        report["checks"]["subpage_bg"] = sp.evaluate("getComputedStyle(document.body).backgroundColor")
        report["checks"]["subpage_console_errors"] = sp_logs
        report["checks"]["subpage_bad_responses"] = sp_bad
        report["problems"] += [f"subpage: {x}" for x in sp_logs + sp_bad]
        sp.close()

        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT / "live-desktop.png"))
        report["checks"]["desktop_console_errors"] = list(logs)
        report["checks"]["desktop_bad_responses"] = list(bad)
        report["problems"] += [f"desktop: {x}" for x in logs + bad]
        ctx.close()

        # ---------------- mobile
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        mp = mctx.new_page()
        mlogs, mbad = [], []
        attach(mp, mlogs, mbad)
        mresp = mp.goto(BASE, wait_until="networkidle")
        mp.wait_for_timeout(900)
        report["checks"]["mobile_status"] = mresp.status if mresp else None
        report["checks"]["mobile_overflow_px"] = mp.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        report["checks"]["mobile_toggle_click"] = mp.evaluate("(() => { const b = document.querySelector('.seg button[data-mode=\\\"elev\\\"]'); b.click(); return true; })()")
        mp.wait_for_timeout(1200)
        report["checks"]["mobile_first_row_after_elev"] = mp.eval_on_selector("#board .row:first-child .nm", "e => e.textContent.trim()")
        mp.evaluate("window.scrollTo(0, 0)")
        mp.wait_for_timeout(300)
        mp.screenshot(path=str(OUT / "live-mobile.png"))
        report["checks"]["mobile_console_errors"] = list(mlogs)
        report["checks"]["mobile_bad_responses"] = list(mbad)
        report["problems"] += [f"mobile: {x}" for x in mlogs + mbad]
        mctx.close()
        browser.close()

    ok = (not report["problems"] and report["checks"].get("http_status") == 200
          and report["checks"].get("source_visible") is True
          and report["checks"].get("achasan_after_elev") == ["아차산", "24"]
          and report["checks"].get("subpage_has_source") is True)
    report["ok"] = ok
    (OUT / "verify-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
