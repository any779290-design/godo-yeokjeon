# 고도역전 (Godo Yeokjeon) — AI 추천 1순위 vs 내 조건 1순위, 해발고도로 뒤집는 등산 현실 검증기

> **GenRank.com 개발 트랙 출품작 D1** · 한 줄: *"AI 6곳은 설악산(1,708.1 m)을 1순위로 뽑았지만, ‘왕초보 · 2시간컷’ 조건을 넣으면 아차산(295.7 m)이 1순위로 뒤집힙니다."*

- 라이브: **https://any779290-design.github.io/godo-yeokjeon/** · 저장소: https://github.com/any779290-design/godo-yeokjeon (`main` 브랜치 · GitHub Pages `main /docs`)
- 데이터: **GenRank.com** 「산 및 등산로」 **2026-53주**(2026-12-27 측정 · 방법론 v7.3) · https://www.genrank.com/ko-kr/c/places-travel-mountains
- 화면 본문·첫 HTML·하위 페이지마다 **`출처: GenRank.com`** 표기, 모든 산·질문·국립공원 데이터 옆에 GenRank.com 페이지 직링크
- AI 보조 고지: 코드·문구·디자인은 **AI(Claude) 보조로 작성하고 사람이 검토·수정**했습니다(화면 하단·이 README).

---

## 1. 무엇을 하는 서비스인가 — “순위표”가 아니라 “내 조건으로 뒤집는 등산 현실 검증기”

산을 고를 때 AI에게 “등산하기 좋은 산”을 물으면 **가장 높은 산이 1위로 오지 않습니다**. GenRank.com 「산 및 등산로」 2026-53주에서 AI 6곳은 1위 설악산(176.2), 2위 아차산(139.6), 3위 북한산(121.1)을 뽑았습니다.

**고도역전**은 이 순위를 **공식 해발고도(산림청 산정보·100대 명산·한국관광공사·서울시)** 와 엮어, 사용자가 **조건 칩 하나를 고르면**

- 왼쪽: **AI 추천 1순위** (GenRank.com 산 및 등산로 1위 = 설악산 1,708.1 m)
- 오른쪽: **내 조건 1순위** (공식 해발고도로 거른 결과 = 예: 아차산 295.7 m)

가 **SVG 고도 단면(같은 눈금 0~2,000 m) 위에서 1:1로 맞붙고, “뒤집힘 / 일치” 판정과 조건에 맞는 산 전체 목록**이 즉시 나오는 인터랙티브 도구입니다. 첫 HTML에 기본 조건(왕초보 · 2시간컷)의 VS 결과·수치·근거가 그대로 들어 있습니다(JavaScript 없이도 읽힘).

### 조건 칩 6개 — 규칙은 화면에 그대로 적습니다(추측 없음)

| 칩 | 규칙(화면 표기 그대로) | 조건에 맞는 산 | 내 조건 1순위 | AI 1순위(설악산)와 |
|---|---|---|---|---|
| 왕초보 · 2시간컷 | 해발 350 m 이하인 산 중 GenRank.com 순위가 가장 높은 산 | 아차산·인왕산·용마산·남산 | **아차산** 295.7 m (AI 2위) | **뒤집힘** |
| 무릎 보호 · 가장 낮은 산 | 해발고도가 가장 낮은 산(오르내림이 가장 적다고 보고 고도만으로 고름) | 남산 | **남산** 262 m (AI 17위) | **뒤집힘** |
| 겨울 눈꽃 설산 | GenRank.com 질문 ‘겨울 눈꽃 산행하기 좋은 산 어디야?’ 1~3위 중 GenRank.com 종합 순위가 가장 높은 산 | 덕유산·태백산·소백산 | **덕유산** 1,614.2 m (AI 4위) | **뒤집힘** |
| 반나절 중급 | 해발 500 m 이상 1,000 m 미만인 산 중 GenRank.com 순위가 가장 높은 산 | 북한산 등 9곳 | **북한산** 835.6 m (AI 3위) | **뒤집힘** |
| 최고 고도 도전 | 해발고도가 가장 높은 산 | 한라산 | **한라산** 1,947.3 m (AI 5위) | **뒤집힘** |
| 정상 인증샷 · 1,000 m+ | 해발 1,000 m 이상인 산 중 GenRank.com 순위가 가장 높은 산 | 설악산 등 11곳 | **설악산** 1,708.1 m (AI 1위) | **일치** |

- 모든 수치는 스냅샷에서 계산합니다(조건을 바꾸거나 새 측정 주가 오면 자동으로 다시 계산).
- “예상 왕복 시간”(해발 100 m당 오르기 12분 + 내리기 8분 + 휴식 20분)과 “난이도 Lv.1~4”(해발 400·800·1,200 m 경계)는 **해발고도만으로 계산한 거친 추정**이며 화면에 그렇게 라벨을 붙입니다. 등산로 거리·경사는 반영하지 않습니다.

### 첫 화면에 바로 보이는 “숫자가 먼저 알려 준 세 가지”(첫 HTML에 수치·근거·라벨 포함)

1. **초보자에게 물었더니** — GenRank.com 질문 “초보자에게 가장 좋은 등산 코스는?” 1~3위 아차산 295.7 m · 인왕산 338 m · 용마산 348 m → **셋 다 해발 350 m 미만**. (확인한 사실 · 질문 페이지 + 공식 해발고도)
2. **국립공원을 물으면** — 1위 옐로스톤 국립공원(136.9, 미국) > 2위 설악산 국립공원(90.9). ‘산 및 등산로’ 1위 설악산과는 다른 순위. (확인한 사실 · GenRank.com 국립공원 2026-53주)
3. **AI 6곳도 서로 다릅니다** — 지리산은 최근 4주 언급 29회 중 12회(41%)가 Claude 한 곳, 아차산은 40회가 6곳에 고루(최대 8회·20%). (확인한 사실 + **해석(데이터에 적힌 이유 아님)** 라벨로 추정 분리)

그 밖에 **이번 주 새 측정(2026-53)에서 지난주와 달라진 곳**(1~10위 변동 + 50위 안 큰 변동)을 첫 화면 아래에 보여 주어 매주 다시 찾아올 이유를 만듭니다.

---

## 2. 실행 방법 (로컬·빌드·배포)

### 요구 사항
- Python 3.10+ (표준 라이브러리만으로 빌드 가능). 폰트 서브셋을 다시 만들려면 `fonttools`(+`brotli`)만 필요하고, 없으면 저장소 `fonts/`의 woff2 사본을 그대로 씁니다.
- Flask로 실시간 API를 붙일 때만 `pip install -r requirements.txt` (Flask 3).

### 1) 빌드 (정적 사이트 생성)
```bash
cd godo-yeokjeon
SITE_URL=https://any779290-design.github.io/godo-yeokjeon/ python3 src/build.py
# → dist/ (index.html, m/<slug>/ ×50, c/<key>/ ×2, q/<slug>/ ×5 = 58 페이지 + sitemap.xml + robots.txt + assets/)
# → docs/ 로 통째로 미러 (GitHub Pages 'Deploy from a branch → main /docs' 가 이 폴더를 서빙)
# 폰트 서브셋을 건너뛰려면 --no-fonts
```

### 2) 로컬에서 열기
```bash
# (a) 정적 배포와 똑같이 (API 서버 없이 스냅샷으로)
python3 -m http.server 8799 -d dist
# → http://127.0.0.1:8799/

# (b) Flask로 (선택) — GENRANK_API_KEY가 있으면 'GenRank API에서 새로 읽기' 버튼이 살아남
pip install -r requirements.txt
export GENRANK_API_KEY=...   # 환경변수로만. 저장소·화면·로그에 쓰지 않습니다
python3 server.py            # → http://127.0.0.1:8787/  · /api/status · /api/live/snapshot
```

### 3) 자동 검증 (Playwright, 로컬·라이브 공용)
```bash
BASE=http://127.0.0.1:8799/ OUT_DIR=/workspace/downloads/genrank-2026 \
  LD_LIBRARY_PATH=/workspace/.cache/render/root/usr/lib/x86_64-linux-gnu python3 scripts/verify_site.py
```
검사 항목: HTTP 200 · 콘솔 오류 0 · 4xx/5xx 0 · 조건 칩 6개와 클릭 결과 · 높이순 토글(첫 줄 한라산, 아차산 고도 23위) · 상세 CTA/체크리스트/보관함 localStorage 유지 · 빈 결과+초기화 · `?demo=` 상태 4종 · 공유 문구 복사 · PNG/`.ics` 다운로드 · 내부 링크·자산 전부 2xx · 하위 페이지 title/canonical/og:image/JSON-LD · 모바일 390px 넘침 0 · `grk_` 패턴 0건. 결과는 `review/verify-report-v2.json` 과 `$OUT_DIR/verify-report.json`.

---

## 3. 사용하는 GenRank.com API v2 경로 (전부 GET · base `https://www.genrank.com/api/v2`)

API 키는 **서버(또는 빌드 스크립트)의 환경변수 `GENRANK_API_KEY`에서만** 읽습니다. 브라우저에서 직접 호출하지 않습니다(CORS 헤더 없음 + 키 비노출). 응답·저장소·화면·로그 어디에도 키 값을 쓰지 않습니다.

| # | 경로 (쿼리 포함) | 어디에 쓰나 | 주요 응답 필드 |
|---|---|---|---|
| 1 | `/categories/places-travel-mountains/rankings?language=ko&limit=50` | 산 50개 AI 순위·점수·지난주 순위, 측정 주(`week_start`)·방법론 버전 | `rankings[].rank/score/previous_rank/slug/name/id`, `week_start`, `previous_week`, `methodology_version`, `total` |
| 2 | `/categories/places-travel-mountains/matrix?language=ko&limit=15` | AI 6곳별 언급 답변 수(4주, 답변 20개 중) · AI별 보기 · 의견 쏠림 지수 | `surfaces[].model_id/name/weight`, `rows[].cells[].mentions/trials`, `window.from_week/to_week` |
| 3 | `/categories/places-travel-mountains/history?language=ko&weeks=9&top=13` | 9주 순위 추이 스파크라인 | `weeks[].week_start`, `entities[]`, `points[].entity_id/week_start/rank` |
| 4 | `/categories/places-travel-mountains/questions?language=ko&limit=50` | 질문 5개 문구·질문 랭킹 점수 | `questions[].slug/text/rank.score` |
| 5 | `/categories/places-travel-mountains/graph?language=ko&nodes=50&min_answers=2` | 함께 불린 산(4주 동시언급) | `nodes[].id/name/answers`, `edges[].a/b/answers/questions/surfaces` |
| 6 | `/categories/places-travel-parks/rankings?language=ko&limit=50` | 국립공원 상위 5개 + GenRank.com 페이지 링크 | `rankings[].rank/name/score/slug` |
| 7 | `/runs?language=ko&weeks=1` | 새 측정 완료 여부(`status: completed`) 확인 | `runs[0].week_start/status/completed_at` |

- **질문별 1~3위**는 API가 직접 주지 않아, GenRank.com 질문 페이지(`https://www.genrank.com/ko-kr/q/<slug>`)에서 확인한 값을 `data/question_top3.json` 에 측정 주별(`week_start` 키)로 적어 두고 `genrank_api.py` 가 그 주 값을 씁니다. (예: 2026-12-27 주 → 등산하기 가장 좋은 산: 북한산·설악산·아차산 / 초보자: 아차산·인왕산·용마산 / 겨울 눈꽃: 덕유산·태백산·소백산)
- `genrank_api.py` 는 API의 모델명(GPT-6 Luna 등)·% 가중치(25, 23…)를 화면 표기(ChatGPT·네이버 AI 브리핑·Claude·Gemini·구글 AI 개요·네이버 AI탭)와 0~1 비율(0.25 …)로 바꿉니다.
- 측정 주 표기: `week_start`(일요일) 다음 날이 속한 ISO 주 번호 → 2026-12-27 → **2026-53** (GenRank.com 공모전 페이지의 “2026-53 주” 표기와 일치).

---

## 4. 스냅샷 갱신 절차 (매주 일요일)

GenRank.com은 **매주 일요일 00:00(KST)** 에 새 측정을 시작해 보통 오전 중에 마칩니다(`/runs` 의 `runs[0].status == "completed"`).

```bash
export GENRANK_API_KEY=...          # 금고/환경변수로만. 셸 기록·문서에 남기지 않음
python3 scripts/refresh_snapshot.py # 1~7번 API 호출 → data/snapshot.json 갱신 → src/build.py 자동 실행(dist/·docs/ 미러)
# 새 주의 질문 1~3위가 GenRank.com 질문 페이지에서 확인되면 data/question_top3.json 의 "<week_start>" 항목에 적는다
python3 scripts/make_og_pages.py    # 페이지별 og 이미지(assets/og/*.png) 재생성 (제목·순위가 바뀌므로)
SITE_URL=https://any779290-design.github.io/godo-yeokjeon/ python3 src/build.py
BASE=https://any779290-design.github.io/godo-yeokjeon/ OUT_DIR=downloads/genrank-2026 python3 scripts/verify_site.py
cd . && git add -A && git commit -m "주간 갱신: 2026-53주" && git push origin main   # docs/ 푸시 → GitHub Pages 자동 배포
```

- 이 사이트는 **매주 수동/예약 갱신** 방식이며, 화면 상태줄에 `측정 주(2026-53주 · 2026-12-27 측정) · 마지막 확인 시각 · 다음 측정 2027-01-03(일)` 을 그대로 표시합니다. `docs/` 를 갱신하지 않으면 오래된 주가 그대로 보이도록 정직하게 남습니다(임의로 최신인 척하지 않음).
- `.github/workflows/` 는 저장소에 없습니다(Pickle GitHub App 토큰에 workflows 권한이 없어 푸시 불가). 저장소 루트의 `genrank_api.py`·`scripts/refresh_snapshot.py` 를 GitHub Actions·예약 작업·cron 어디서든 그대로 실행할 수 있습니다.
- 일요일 API 한도는 분당 10·하루 100 요청(대회 참가 키). 위 7개 경로 + 필요 시 질문 페이지 확인으로 충분합니다.

---

## 5. 안정성 — 빈 결과 · 느린 응답 · 요청 실패 화면

정적 배포는 스냅샷이 HTML/JS에 내장되어 있어 즉시 열리지만, **Flask로 직접 띄웠을 때의 실제 API 요청**과 **어떤 조건에서도 상태 화면이 어떻게 보이는지**를 모두 구현·검증할 수 있게 했습니다.

| 상태 | 실제 동작 | 미리보기 주소 |
|---|---|---|
| 로딩 | API를 읽는 동안 VS 영역·목록 자리에 **스켈레톤**(`#vsSkeleton`, `#boardSkeleton`)을 표시 | `/?demo=loading` |
| 느린 응답 | 2.5초가 지나도 응답이 없으면 상단에 **“응답이 평소보다 느립니다(2.5초 초과)”** 배너 + “스냅샷으로 계속” 버튼 | `/?demo=slow` |
| 요청 실패 | fetch 8초 타임아웃(AbortController)|HTTP 4xx·5xx·네트워크 오류 → **오류 배너 + “다시 시도” 버튼**, 저장된 스냅샷으로 계속 표시 | `/?demo=error` |
| 빈 결과 | 검색어가 상위 50위 밖이거나 필터 결과가 0곳이면 **“조건에 맞는 산이 없습니다” + “조건 초기화” 버튼**(`#emptyState`) | `/?demo=empty` 또는 검색창에 없는 이름 |

- 실제 코드 경로: `app.js` 의 `fetchTimeout(url, 8000)`(타임아웃) · `slowTimer`(2.5초) · `tryLive()` → 성공 시 재렌더, 실패 시 `showBanner('error')` · `attemptRetryStatic()`(정적 배포에서 “다시 시도”) · `showEmpty()/hideEmpty()`.
- 키 없음/키 미설정(Flask `/api/status` → `api_configured:false`)이면 토스트로 “저장된 스냅샷을 보여 줍니다”를 표시하고 계속 동작합니다.
- 첫 HTML에는 위 배너·스켈레톤·빈 화면 마크업이 `hidden` 상태로 들어 있어, JavaScript를 읽지 않고 HTML만 봐도 처리가 존재함을 확인할 수 있습니다.

### 다시 찾아올 이유 (재방문 · 이어 하기)

- **관심 산 보관함(localStorage)**: 산 상세의 ‘☆ 관심 산 보관함에 담기’ → 담을 때 순위와 지금 순위를 나란히(`담을 때 4위 → 지금 3위 ▲1`). 다음 주 일요일 새 측정이 오면 보관함에서 변동을 바로 비교.
- **준비물 체크리스트(localStorage)**: 산마다 해발·계절에 맞춘 6~8개 항목(물·간식·신발·보조배터리·방풍 겉옷·손전등·아이젠·장갑·모자), 체크 상태 저장 + “아차산 준비 1/6”.
- **일요일 09:00 알림(.ics)**: 다음 측정 일요일부터 8주 반복 일정 파일 다운로드.
- **공유**: 고른 조건의 VS 결과를 1080×1350 PNG 카드로 저장 / 한 줄 요약 문구를 클립보드로 복사.
- **주간 변동**: 이번 주 새 측정에서 바뀐 1~10위와 큰 변동 산.

---

## 6. 다음에 할 일 CTA (산 상세 · VS 결과마다)

- **지도(들머리 찾기)**: 네이버지도 `https://map.naver.com/p/search/<산> 등산로` · 구글 지도 `https://www.google.com/maps/search/?api=1&query=<산> 등산로` (둘 다 HTTP 200 확인)
- **날씨**: 기상청 날씨누리 단기예보 `https://www.weather.go.kr/w/weather/forecast/short-term.do` (공식)
- **공식 안내**: 국립공원공단 산행 코스 `https://www.knps.or.kr/front/portal/visit/visitCourseMain.do`
- **GenRank.com**: 그 산의 엔티티 페이지 `https://www.genrank.com/ko-kr/e/<slug>`, 카테고리 `.../c/places-travel-mountains`, 질문 페이지
- **해발고도 출처**: 산별 `elevation_source_url` (산림청·한국관광공사·서울시 등)
- **예상 왕복 시간 · 난이도 · 준비물 체크리스트**(위 참고, 추정 라벨 명시)

---

## 7. 검색 노출 (SEO)

- 정적 HTML **58페이지**: `/` · 산 50개 `/m/<slug>/` · 카테고리 2개 `/c/places-travel-mountains/`, `/c/places-travel-parks/` · 질문 5개 `/q/<slug>/`
- **페이지마다 다른** `<title>`, `<meta name="description">`, `canonical`, `og:title`, `og:description`, `og:url`, `og:image`(페이지별 PNG 57장 `assets/og/*.png`, 1200×630), `twitter:*`
- **JSON-LD**: 메인 `WebApplication` + `ItemList` / 산 페이지 `WebPage`(Place + 속성) + `BreadcrumbList` / 카테고리 `CollectionPage` + `ItemList` / 질문 `FAQPage`
- `sitemap.xml`(`lastmod` = 측정일) · `robots.txt`(차단 없음) · 본문이 첫 HTML에 정적으로 존재(JS 없이 읽힘)

---

## 8. 데이터 출처와 표기 원칙

- **GenRank.com** — 「산 및 등산로」 2026-53주(2026-12-27 측정 · 방법론 v7.3 · 질문 5 · 브랜드 224) · 「국립공원」 2026-53주. 스냅샷: 2026-12-27 07:42 KST API v2 조회(`meta.api_fetched_at`, `api_run_status: completed`).
- **해발고도** — 산림청 산정보 서비스(공공데이터포털 15058662), 산림청 100대 명산, 한국관광공사 TourAPI, 서울시. 고도 데이터가 있는 국내 **24개 산**만 고도순에 넣습니다(능선·둘레길·해외 트레킹 26개 제외). 아차산은 자료에 따라 295.7 m(한국관광공사·서울시) / 286.8 m(구리시) 차이가 있어 기준을 함께 표기합니다.
- **GenRank.com 점수**는 AI가 그 브랜드를 더 자주·더 앞서 언급한 정도를 합산한 값이며 **품질·판매 순위가 아닙니다**.
- 추측과 사실을 분리합니다: ‘해석(데이터에 적힌 이유 아님)’, ‘추정(해발 기준 거친 추정)’ 라벨을 붙이고, 링크는 실제로 열리는 것만 씁니다.

---

## 9. 폴더 구조

```
godo-yeokjeon/
├── README.md                  이 문서
├── genrank_api.py             GenRank.com API v2 → 스냅샷 변환 (경로 7개, 주 표기, top3 병합)
├── server.py                  Flask(선택): dist/ 서빙 + /api/status + /api/live/snapshot (키는 env)
├── requirements.txt           Flask
├── data/
│   ├── snapshot.json          2026-53주 스냅샷 (출처·조회 시각·해발고도 출처·9주 추이·AI별 언급·동시언급)
│   └── question_top3.json     질문별 1~3위 (GenRank.com 질문 페이지 확인값 · 측정 주별)
├── src/
│   ├── build.py               SSG: 스냅샷 → dist/ 58페이지 + sitemap + JSON-LD + docs 미러
│   ├── app.js                 조건 칩·VS·고도 단면·보드·상세·체크리스트·보관함·상태 처리·공유·.ics·실시간 API
│   └── styles.css             잉크빛 배경 + 주황(AI)/연초록(고도), 그라데이션·이모지 없음
├── assets/og.png              메인 og:image (1200×630)
├── assets/og/*.png            페이지별 og:image 57장 (scripts/make_og_pages.py)
├── fonts/                     폰트 서브셋 woff2 사본 (Pretendard·Noto Serif KR, OFL)
├── scripts/
│   ├── refresh_snapshot.py    API v2로 data/snapshot.json 갱신 + 빌드
│   ├── make_og_pages.py       페이지별 og PNG 생성 (Pillow)
│   ├── verify_site.py         Playwright 자동 검증 (로컬·라이브)
│   ├── make_og.py             메인 og.png 캡처(Playwright)
│   └── screenshot.py          검수용 스크린샷
├── dist/                      빌드 산출 (실제 서빙 파일)
├── docs/                      GitHub Pages 서빙 사본 (dist → docs 미러)
└── review/                    검증 리포트 (verify-report-v2.json 등)
```

---

## 10. 배포 상태

- **라이브**: https://any779290-design.github.io/godo-yeokjeon/ — GitHub Pages **Deploy from a branch → `main` / `/docs`**
- **저장소**: https://github.com/any779290-design/godo-yeokjeon (PUBLIC)
- **Actions Secrets**: `GENRANK_API_KEY` 는 저장소에 없습니다(앱 권한에 secrets 없음). 키는 갱신 스크립트를 돌리는 환경변수로만 씁니다.
- **워크플로 파일 없음**: `.github/workflows/` 는 푸시하지 않습니다(workflows 권한 없음). 브랜치 배포(`main /docs`)로 서빙합니다.

## 11. AI 도구 사용 범위 (고지)

- **코드·디자인·문구**: AI 보조(Claude)로 작성, 사람이 검토·수정. 생성 도구 템플릿 그대로 쓴 부분 없음. 화면 하단(모든 페이지)에도 같은 고지.
- **데이터**: GenRank.com API v2(2026-12-27 07:42 KST 조회) 스냅샷 + GenRank.com 질문 페이지(질문별 1~3위). 해발고도는 산림청·한국관광공사·서울시 등 공공 출처.
- **폰트**: Pretendard(OFL) · Noto Serif KR(OFL), 사이트 문구만 서브셋.
- **외부 라이브러리**: 런타임 JS 의존성 0(순수 HTML/CSS/JS). 서버는 Flask(선택). og 이미지 생성만 Pillow.
- **API 키**: 환경변수 `GENRANK_API_KEY` 로만 읽고 저장소·화면·응답·로그에 쓰지 않습니다. 푸시 전후 `git grep`·라이브 평문 검색으로 `grk_` 패턴 0건 확인.

## 12. 알려진 한계

- 조건 칩 규칙은 **해발고도·GenRank 순위·질문 1~3위**만 씁니다. 등산로 거리·경사·교통편 데이터는 없어 “무릎 보호”는 ‘해발 최저’로 근사했고, 예상 왕복 시간·난이도는 거친 추정입니다(화면 라벨 표시).
- AI별 언급 매트릭스·의견 쏠림 지수는 GenRank.com 공개 범위와 같이 상위 15개 산만.
- 질문별 1~3위는 `data/question_top3.json` 에 주별로 기록한 값이며, 새 주에 아직 기록하지 않으면 “다음 스냅샷 갱신 때 반영됩니다”로 표시합니다.
- 정적 배포에는 서버 API가 없어 실시간 호출은 Flask로 띄웠을 때만 동작합니다. 상태 화면은 `?demo=loading|slow|error|empty` 로 재현할 수 있습니다.
- 아차산 해발고도는 자료별 차이(295.7 m / 286.8 m)를 함께 표기합니다.
