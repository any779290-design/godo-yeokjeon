#!/usr/bin/env python3
"""페이지별 og:image (1200×630 PNG)를 만듭니다 → assets/og/*.png

- 산(m-01..50), 카테고리(c-*), 질문(q-*)마다 다른 제목·수치가 들어간 공유 카드.
- 폰트: Pretendard(OFL) · Noto Serif KR(OFL). Pillow만 씁니다.
사용:  python3 scripts/make_og_pages.py
"""
import json
import re
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "og"
SNAP = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
SERIF = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"
SANS_R = "/workspace/work/fonts/Pretendard-Regular.otf"
SANS_M = "/workspace/work/fonts/Pretendard-Medium.otf"
SANS_B = "/workspace/work/fonts/Pretendard-Bold.otf"
INK = (12, 15, 14)
PAPER = (241, 237, 226)
MUTED = (152, 162, 154)
FAINT = (108, 118, 111)
AI = (242, 112, 58)
ELEV = (168, 217, 106)
W, H = 1200, 630


def F(path, size):
    return ImageFont.truetype(path, size)


def elev_text(m):
    return re.sub(r"\.0$", "", f"{float(m['elevation_m']):,.1f}") + " m"


def wrap(draw, text, font, maxw):
    lines, cur = [], ""
    for ch in text:
        if draw.textlength(cur + ch, font=font) > maxw and cur:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def base_card(kicker, title, lines, accent, peaks=None, footer=None):
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    d.text((64, 44), "고도역전", font=F(SERIF, 34), fill=PAPER)
    t2 = "출처: GenRank.com · " + str(SNAP["meta"]["week_label"]) + "주"
    d.text((W - 64 - d.textlength(t2, font=F(SANS_M, 24)), 52), t2, font=F(SANS_M, 24), fill=MUTED)
    d.line([(64, 102), (W - 64, 102)], fill=(60, 66, 62), width=2)
    d.text((64, 138), kicker, font=F(SANS_B, 26), fill=accent)
    # title wrap (serif 82 → shrink if long)
    size = 88 if len(title) <= 10 else (68 if len(title) <= 16 else 52)
    tf = F(SERIF, size)
    y = 186
    for ln in wrap(d, title, tf, W - 128)[:3]:
        d.text((64, y), ln, font=tf, fill=PAPER)
        y += int(size * 1.18)
    y += 12
    for ln in lines[:4]:
        d.text((64, y), ln, font=F(SANS_M, 28), fill=MUTED)
        y += 42
    if peaks:
        # 오른쪽 아래에 고도 실루엣 두 개(같은 눈금)
        maxe = 2000.0
        base_y = H - 96
        for i, (val, col) in enumerate(peaks):
            cx = W - 330 + i * 110
            hh = val / maxe * 230
            d.polygon([(cx - 90, base_y), (cx, base_y - hh), (cx + 90, base_y)], fill=col)
        d.line([(W - 480, base_y), (W - 64, base_y)], fill=(80, 88, 82), width=2)
    if footer:
        d.text((64, H - 66), footer, font=F(SANS_R, 22), fill=FAINT)
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    wk, ed = SNAP["meta"]["week_label"], SNAP["meta"]["edition_date"]
    foot = f"GenRank.com 산 및 등산로 {wk}주({ed} 측정) · 해발고도: 산림청·한국관광공사 등 · 고도역전"
    for m in SNAP["mountains"]:
        if m.get("is_mountain"):
            kicker = f"AI {m['rank']}위 · 해발 {elev_text(m)} · 고도 {m['elevation_rank']}위"
            lines = [f"GenRank.com 점수 {float(m['score']):.1f} · {m.get('peak') or m['name']}",
                     f"AI가 뽑은 순위를 해발고도로 다시 세우면 고도 {m['elevation_rank']}위"]
            img = base_card(kicker, m["name"], lines, ELEV, peaks=[(float(m["elevation_m"]), AI), (float(m["elevation_m"]), ELEV)][:1], footer=foot)
        else:
            kicker = f"AI {m['rank']}위 · 능선·트레킹 코스 (해발고도 미확인)"
            lines = [f"GenRank.com 점수 {float(m['score']):.1f}", "고도순에는 넣지 않습니다"]
            img = base_card(kicker, m["name"], lines, AI, footer=foot)
        img.save(OUT / f"m-{m['rank']:02d}.png", optimize=True)
    # categories
    top = [m for m in sorted(SNAP["mountains"], key=lambda x: x["rank"]) if m.get("is_mountain")][:3]
    img = base_card("산 및 등산로 카테고리 · 상위 50개 + 공식 해발고도",
                    "산 및 등산로 순위",
                    [f"1위 {top[0]['name']} {top[0]['score']:.1f} · 2위 {top[1]['name']} {top[1]['score']:.1f} · 3위 {top[2]['name']} {top[2]['score']:.1f}",
                     f"해발고도로 다시 세우면 {top[1]['name']}은 고도 {top[1]['elevation_rank']}위 · 한라산 1,947.3 m 1위"],
                    ELEV, peaks=[(1947.3, ELEV)], footer=foot)
    img.save(OUT / "c-places-travel-mountains.png", optimize=True)
    pp = SNAP["parks"]
    img = base_card("국립공원 카테고리 · 상위 5개", "국립공원을 물으면 1위는 미국",
                    [f"1위 {pp[0]['name']} {pp[0]['score']:.1f} · 2위 {pp[1]['name']} {pp[1]['score']:.1f} · 3위 {pp[2]['name']} {pp[2]['score']:.1f}", "같은 AI 6곳이 ‘국립공원’을 물었을 때의 순위"],
                    AI, footer=foot)
    img.save(OUT / "c-places-travel-parks.png", optimize=True)
    for q in SNAP["questions"]:
        t3 = []
        for n in q["top3"]:
            mm = next((x for x in SNAP["mountains"] if x["name"] == n), None)
            t3.append(n + (f" {elev_text(mm)}" if mm and mm.get("is_mountain") else ""))
        img = base_card(f"GenRank.com 질문 · {wk}주", q["text"], ["1위 " + t3[0] if len(t3) > 0 else "", "2위 " + t3[1] if len(t3) > 1 else "", "3위 " + t3[2] if len(t3) > 2 else ""], AI, footer=foot)
        img.save(OUT / f"q-{q['slug']}.png", optimize=True)
    n = len(list(OUT.glob("*.png")))
    print(f"wrote {n} og images → {OUT}")


if __name__ == "__main__":
    main()
