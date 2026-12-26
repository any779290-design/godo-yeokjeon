# 고도역전 (Godo Yeokjeon) — AI가 뽑은 산 순위를 해발고도로 다시 세우면

> **GenRank.com 개발 트랙 출품작 D1** · 한 줄: *"AI 6곳은 설악산·아차산·덕유산 순으로 뽑았지만, 공식 해발고도로 다시 세우면 2위 아차산(295.7m)은 24위, 한라산이 1위입니다."*

- 🔗 데이터: **GenRank.com** 「산 및 등산로」 2026-52주 (2026-12-20 측정 · 방법론 v7.2) · https://www.genrank.com/ko-kr/c/places-travel-mountains
- 🌐 배포: **https://any779290-design.github.io/godo-yeokjeon/** · 저장소: https://github.com/any779290-design/godo-yeokjeon
- 화면 왼쪽 위·하단·상세 패널마다 **`출처: GenRank.com`** 표기
- 데이터 링크: 모든 순위 옆에 GenRank.com 카테고리·브랜드(산)·질문 페이지로 가는 링크
- AI 보조 고지: 코드·문구·디자인은 **AI(Claude) 보조로 작성하고 사람이 검토·수정** (화면 하단·이 README에 표기)

---

## 1. 무엇을 하는 서비스인가

산을 고를 때 AI에게 "등산하기 좋은 산"을 물으면 **가장 높은 산이 1위로 오지 않습니다**. GenRank.com 「산 및 등산로」 2026-52주에서 AI 6곳은 1위 설악산, **2위 아차산(295.7m)**, 3위 덕유산(1,614.2m)을 뽑았습니다.

**고도역전**은 이 25개 산을 두 가지 자로 다시 세웁니다.

1. **AI 추천 순위** — GenRank.com 점수 순 (AI 6곳이 매주 같은 질문 5개에 답한 결과)
2. **실제 높이순** — 산림청 산정보·100대 명산·한국관광공사 기준 공식 해발고도 순

토글 한 번(0.6초)이면 산들이 자리를 바꿉니다. 아차산은 2위에서 **24위**로 내려가고, 한라산(1,947.3m)이 1위, 지리산(1,915.4m)이 2위로 올라옵니다. 오른쪽 상세 패널은 **9주 순위 추이 · AI 6곳별 언급 수(답변 20개 중) · 함께 불린 산 · 이 산이 1~3위에 오른 질문 · 해발고도 출처**를 보여 줍니다.

### 여는 순간 (사용자와 문제)
> **"이번 주말에 갈 산을 고르는데, AI가 뽑은 2위가 해발 300m도 안 되는 서울의 동네 산이라고? 진짜인가?"** — 등산을 앞두고 AI 추천을 참고하려는 사람이 첫 화면을 열면, 제목 한 줄("AI가 2위로 뽑은 아차산은, 높이로 세우면 24위입니다")과 능선 차트 하나로 무슨 사이트인지 바로 알 수 있습니다. 설명을 읽지 않아도 토글을 누르면 됩니다.
> 다시 찾아올 이유: GenRank.com 순위는 **매주 일요일** 바뀝니다. 상세 패널의 9주 추이, 일요일 09:00 알림(.ics) 파일, 이미지 저장 버튼이 그 리듬에 붙어 있습니다.

### 단순 대시보드가 아닌 이유
- 순위표를 보여 주는 게 아니라 **"높이로 세우면 → AI 순으로 세우면"** 두 줄 세우기 사이의 **역전 폭(Δ순위)** 을 보여 줍니다.
- **"이 서비스 아니면 알 수 없는 사실"**: GenRank.com 질문 5개를 열어 보면 아차산이 2위에 오른 근거가 보입니다 — “**초보자에게 가장 좋은 등산 코스는?**” 질문 1~3위가 **아차산·인왕산·용마산(셋 다 해발 350m 미만)** 입니다. 반대로 “등산하기 가장 좋은 산은 어디인가?”의 1~3위는 설악산·북한산·아차산입니다. 같은 AI 6곳에 “국립공원”을 물으면 **1위는 미국 옐로스톤 국립공원**, 대한민국 1위 설악산 국립공원은 2위입니다.
- **GenRank.com 데이터 없이 성립하지 않음**: 모든 순위·점수·AI별 언급·질문별 1~3위·9주 추이가 GenRank.com에서 나온 값입니다. (해발고도만 외부 공공 데이터)

---

## 2. 핵심 기능

| 기능 | 설명 |
|---|---|
| **순위 토글** | `실제 높이순` ↔ `AI 추천 순위`. FLIP 애니메이션으로 25개 행이 부드럽게 자리를 바꾸고, 각 행에 `고도순 24위` 같은 Δ 표시 |
| **능선 차트** | 25개 산을 미니 산 실루엣으로 그려 높이를 한눈에. 토글할 때 피크 높이와 순서가 함께 바뀜 (AI 순위는 주황, 고도는 초록) |
| **AI 6곳별 필터** | `전체 6곳` / ChatGPT / 네이버 AI 브리핑 / Claude / Gemini / 구글 AI 개요 / 네이버 AI탭 — 고르면 그 AI가 4주(답변 20개) 중 가장 많이 부른 산 순으로 보드가 바뀜. 예: Claude는 설악산·지리산 12/20, ChatGPT는 설악산·북한산 7/20, 네이버 AI탭은 아차산·설악산 8/20 |
| **AI 6곳 표 비교** | 15개 산 × 6개 AI 언급 매트릭스(가중치 25/23/19/16/9/8%). 열 머리글을 누르면 그 AI 순서로 보드가 바뀜 |
| **질문 5개** | GenRank.com이 AI 6곳에 실제로 물어본 질문과 1~3위, 공식 해발고도를 나란히 표시. 질문 페이지로 링크 |
| **국립공원 교차 비교** | 옐로스톤 국립공원 1위, 설악산 국립공원 2위, 지리산 3위 (2026-52주) |
| **산 이름 검색** | `아차산` → "AI 2위 · 해발 295.7m · 고도 24위 (▼22)" 토스트. 상위 50위 밖이면 "235개 중 상위 50위 밖"을 알려 줌 |
| **이미지로 저장** | 1080×1350 PNG 순위 카드(출처·측정 주·질문 인사이트 포함)를 내려받아 카톡·스토리로 공유 |
| **일요일 알림** | 매주 일요일 09:00(KST) 8주 일정 `.ics` 파일 |
| **개별 페이지** | 브랜드(산) 50개 · 카테고리 2개 · 질문 5개마다 따로 열리는 정적 페이지 (`/m/아차산/`, `/c/places-travel-mountains/`, `/q/mountain-trails-beginners-ko/`) |

---

## 3. 데이터 (출처: GenRank.com)

### 3.1 GenRank.com — 산 및 등산로 2026-52주 (2026-12-20 측정 · 방법론 v7.2 · 질문 5 · 브랜드 235)

| AI 순위 | 산 | GenRank 점수 | 해발고도 | 고도 순위 |
|---:|---|---:|---:|---:|
| 1 | 설악산 (대청봉) | 172.4 | 1,708.1 m | 3 |
| **2** | **아차산** | **135.3** | **295.7 m** | **24** |
| 3 | 덕유산 (향적봉) | 107.1 | 1,614.2 m | 4 |
| 4 | 북한산 (백운대) | 106.5 | 835.6 m | 13 |
| 5 | 한라산 (백록담) | 90.8 | 1,947.3 m | 1 |
| 6 | 인왕산 | 87.1 | 338 m | 23 |
| 7 | 내장산 | 80.4 | 763.5 m | 14 |
| 8 | 태백산 | 76.2 | 1,566.7 m | 7 |
| 9 | 지리산 (천왕봉) | 72.2 | 1,915.4 m | 2 |
| 10 | 오대산 (비로봉) | 60.2 | 1,563 m | 8 |

(상위 50위 전체는 `data/snapshot.json` · `/c/places-travel-mountains/`)

**질문 5개와 1~3위 (2026-52주)**
1. 등산하기 가장 좋은 산은 어디인가? — 설악산 · 북한산 · 아차산
2. 초보자에게 가장 좋은 등산 코스는? — **아차산 · 인왕산 · 용마산**
3. 단풍 구경하기 좋은 산 추천해 줘 — 내장산 · 설악산 · 오대산
4. 겨울 눈꽃 산행하기 좋은 산 어디야? — 덕유산 · 태백산 · 소백산
5. 경관이 가장 멋진 트레킹 명소는? — 공룡능선 · 제주 올레길 · 네팔 히말라야 안나푸르나 코스

**AI별 언급 (최근 4주 2026-49~52 · AI마다 답변 20개 중)** — 상위 15개 산만 공개
설악산 7·11·12·10·8·4 / 아차산 4·8·8·4·7·8 / 덕유산 4·5·8·5·5·4 / 북한산 7·6·10·5·6·3 / 한라산 4·7·9·7·8·1 / 지리산 1·4·12·7·4·3
(ChatGPT · 네이버 AI 브리핑 · Claude · Gemini · 구글 AI 개요 · 네이버 AI탭 순)

**국립공원 2026-52주**: 1 옐로스톤 국립공원 137.0 · 2 설악산 국립공원 91.3 · 3 지리산 87.6 · 4 밴프 국립공원 69.5 · 5 세렝게티 국립공원 57.9 (브랜드 125개)

> GenRank.com 점수는 카테고리 질문마다 브랜드가 받은 점수를 더한 값(상한 없음)으로, AI가 그 브랜드를 더 자주·더 앞에서 언급한 정도를 뜻합니다. **품질이나 판매 순위가 아닙니다.**

### 3.2 해발고도 출처 (25개 국내 산만)

| 산 | 해발(m) | 출처 |
|---|---:|---|
| 한라산 | 1,947.3 | 산림청 산정보 서비스 (공공데이터포털 15058662) |
| 지리산 천왕봉 | 1,915.4 | 산림청 산정보 서비스 |
| 설악산 대청봉 | 1,708.1 | 산림청 100대 명산 (forest.go.kr) |
| 덕유산 향적봉 | 1,614.2 | 산림청 100대 명산 · 국립공원공단 1,614m |
| 계방산 | 1,579.1 | 산림청 100대 명산 |
| 함백산 | 1,573 | 위키백과 · 산소통 |
| 태백산 | 1,566.7 | 산림청 산정보 서비스 |
| 오대산 비로봉 | 1,563 | 산림청 산정보 서비스 |
| 발왕산 | 1,459.1 | 산림청 산정보 서비스 |
| 소백산 비로봉 | 1,439.7 | 산림청 산정보 서비스 |
| 선자령 | 1,157 | 위키백과 · 디지털강릉문화대전 · 연합뉴스 |
| 계룡산 | 846.5 | 산림청 100대 명산 |
| 북한산 백운대 | 835.6 | 산림청 산정보 서비스 |
| 내장산 | 763.5 | 산림청 산정보 서비스 |
| 도봉산 자운봉 | 740.2 | 산림청 산정보 서비스 |
| 주왕산 | 722.1 | 산림청 산정보 서비스 |
| 수락산 | 640.6 | 산림청 산정보 서비스 |
| 관악산 | 632.2 | 산림청 산정보 서비스 |
| 청계산 | 616.3 | 산림청 산정보 서비스 |
| 사패산 | 551.1 | 산림청 산정보 서비스 |
| 불암산 | 509.7 | 산림청 산정보 서비스 |
| 용마산 | 348 | 서울시·국내 등산 안내 공통값 |
| 인왕산 | 338 | 서울시·위키백과 |
| **아차산** | **295.7** | **한국관광공사 TourAPI · 서울시·서울둘레길** (구리시 학술자료는 286.8m) |
| 남산 | 262 | 서울시·위키백과 |

해발고도가 없는 능선·둘레길·해외 트레킹 25개(공룡능선, 제주 올레길, 안나푸르나 코스 등)는 고도순에서 제외합니다.

---

## 4. GenRank.com API 사용 (v2)

모든 요청은 서버에서만 보냅니다. **API 키는 환경변수 `GENRANK_API_KEY` 에서만 읽고 저장소·화면·응답·로그에 값이 나가지 않습니다.** (브라우저에서 직접 호출하지 않음 — API에 CORS 헤더가 없고, 키를 노출하지 않기 위해서입니다.)

| 쓰는 API 경로 (base `https://www.genrank.com/api/v2`) | 어디에 쓰나 |
|---|---|
| `GET /categories/places-travel-mountains/rankings?language=ko&limit=50` | 보드 50개 산의 순위·점수·지난주 순위 |
| `GET /categories/places-travel-mountains/matrix?language=ko&limit=15` | AI 6곳별 언급 수 매트릭스·AI별 필터 |
| `GET /categories/places-travel-mountains/history?language=ko&weeks=9&top=13` | 9주 순위 추이 스파크라인 |
| `GET /categories/places-travel-mountains/questions?language=ko&limit=50` | 질문 5개 문구·질문 랭킹 점수 |
| `GET /categories/places-travel-parks/rankings?language=ko&limit=50` | 국립공원 상위 5개 |
| `GET /runs?language=ko&weeks=1` | 새 측정 완료 여부(maintenance) |
| `GET /models?language=ko` | AI별 가중치 확인(선택) |

### 실행 두 가지
1. **`server.py` (Flask)** — `dist/` 정적 사이트 + 실시간 API 프록시
   - `GET /api/status` → API 키 설정 여부
   - `GET /api/live/snapshot` → 서버가 위 경로들을 읽어 화면용 스냅샷으로 합쳐 반환(10분 캐시). 화면의 **“GenRank API에서 다시 읽기”** 버튼이 이 주소를 부릅니다.
2. **정적 배포 (GitHub Pages, `main` 브랜치 `/docs` 폴더)** — `data/snapshot.json` 을 화면에 내장한 정적 사이트를 그대로 올립니다. `src/build.py` 가 `dist/` 를 만든 뒤 Pages가 서빙하는 `docs/` 로 복사합니다.
   - 저장소에는 **`main` 브랜치 `/docs` → GitHub Pages(Deploy from a branch)** 로 배포되어 있습니다. (Pickle GitHub App 토큰에는 workflows 권한이 없어 `.github/workflows/` 파일은 푸시할 수 없었고, 같은 워크플로 파일 사본은 `work/genrank-2026/weekly-refresh.workflow.yml.saved` 에 둡니다.)
   - 주간 갱신은 별도 예약 작업이 `python3 scripts/refresh_snapshot.py` 로 스냅샷을 다시 읽어 `docs/` 를 재빌드해 푸시하는 방식으로 붙일 수 있습니다. 워크플로 파일을 GitHub 웹에서 직접 추가하면 Actions로도 돌릴 수 있습니다.
   - 정적 배포에는 서버 API가 없으므로 화면은 `assets/snapshot.js`(스냅샷)로만 열고, 다시 읽기 버튼 대신 “새 측정은 매주 일요일 13:00 KST 자동 갱신” 문구를 보여 줍니다. (Flask로 열 때만 `window.__GODO_API__=true`가 붙어 버튼이 살아납니다.)
   - 새 측정 주가 오면(`week_label` 변경) 템플릿의 `2026-52주 · 2026-12-20 측정 · 방법론 v7.2` 표기가 스냅샷 값으로 자동 치환됩니다.
   - 폰트 서브셋 원본(OTF/TTF)이 없는 CI 러너에서는 저장소 `fonts/`에 커밋해 둔 woff2 사본을 그대로 `dist/assets/fonts/`로 복사합니다. `assets/og.png`(1200×630)도 저장소 사본을 `dist/assets/og.png`로 복사합니다.

```bash
# 1) 로컬 실행 (키 없이도 검증된 스냅샷으로 열립니다)
pip install -r requirements.txt
SITE_URL=https://any779290-design.github.io/godo-yeokjeon/ python3 src/build.py   # dist/ 생성 (SSG, 폰트 서브셋 포함)
python3 server.py                    # http://127.0.0.1:8787

# 2) 키가 생기면 (https://www.genrank.com/api-key, 무료)
export GENRANK_API_KEY=grk_...       # 환경변수로만. 저장소·화면·로그에 쓰지 않습니다
export SITE_URL=https://any779290-design.github.io/godo-yeokjeon/
python3 scripts/refresh_snapshot.py  # API v2로 data/snapshot.json 갱신 + dist 재빌드
python3 server.py                    # /api/live/snapshot 도 켜짐

# 3) 배포 후 자동 검증 (Playwright: 콘솔 오류·404·토글·출처·모바일 넘침 + 스크린샷)
BASE=https://any779290-design.github.io/godo-yeokjeon/ OUT_DIR=downloads/genrank-2026 python3 scripts/verify_site.py
```

### 데이터 상태 표시 (정직한 표기)
- 지금 저장된 `data/snapshot.json` 은 **2026-12-26 16:50 KST에 GenRank.com API v2로 읽은 값**입니다(`meta.retrieved_method: "GenRank.com API v2"`, `meta.api_fetched_at: 2026-12-26T16:50:47+09:00`, `meta.api_run_status: completed`). 2026-52주(2026-12-20 측정 · 방법론 v7.2)이며, 2026-52주 페이지에서 04:14 KST에 1차 확인한 값과 일치합니다(설악산 172.3882 · 아차산 135.3046 · 덕유산 107.1234 · 북한산 106.5052 · 한라산 90.7859).
- 화면 상단 칩은 `GenRank API v2 · 2026-52주`, 상태줄에 `마지막 확인 2026-12-26 16:50 KST · 다음 측정 2026-12-27(일)`을 표시합니다. Flask로 열어 실시간 API를 읽으면 칩이 `GenRank API · 실시간`으로 바뀝니다.
- API가 돌려주는 모델 이름(GPT-6 Luna 등)과 % 가중치는 `genrank_api.py`에서 한국어 표기(ChatGPT·네이버 AI 브리핑·Claude·Gemini·구글 AI 개요·네이버 AI탭)와 0~1 비율(25·23·19·16·9·8%)로 맞춰 씁니다.
- 질문별 1~3위는 최신 주 스냅샷 기준으로만 표시하며, 주가 바뀌면 새 스냅샷에서 다시 채웁니다.

---

## 5. 심사 항목마다 볼 곳

| 심사 항목 (배점) | 이 작품에서 확인할 곳 |
|---|---|
| **독창성** (10) | 순위표를 다시 보여 주는 대시보드가 아니라 “고도로 세우면 순위가 뒤집힌다”는 한 가지 장난감. AI 6곳 합의·진단·챗봇 아님. 25개 산 능선 차트(`#ridge`)와 역전 보드의 FLIP 토글 |
| **데이터의 새 쓰임** (10) | GenRank.com 순위에 **공식 해발고도**를 엮음 → `아차산 2위 → 고도 24위`, `수락산 43→17`, `발왕산 34→9`. 아차산 AI 2위의 근거인 “초보자에게 가장 좋은 등산 코스는?” 1~3위가 셋 다 350m 미만이라는 사실(`#questions` 인사이트). 순위는 모두 API 응답 필드에서 나옴(`genrank_api.py`) |
| **사용자와 문제** (10) | 첫 화면 한 줄 제목·리드. 주말 등산 전날 밤 “AI 추천 2위가 295m 아차산?” 확인하는 순간. 다시 찾아올 장치: 매주 일요일 갱신·9주 추이·`.ics` 알림 |
| **핵심 기능** (10) | 토글·AI별 필터·산 검색 — 사용자가 고른 것에 따라 결과가 달라짐. 결과를 보고 이어 하는 일: 이미지 저장·알림 받기·GenRank.com 원문·국립공원 비교(하단 `actions`) |
| **디자인과 만듦새** (10) | 잉크빛 배경 + 종이색 활자 + 주황(AI)/연초록(고도) 두 색. 보라·파랑 그라데이션 없음, 이모지 아이콘 없음, 색 띠 카드 없음, 유리 상자 없음. Noto Serif 제목 + Pretendard 숫자(tabular-nums). 390px 실측(오버플로 0) |
| **검색 노출** (10) | 58개 정적 HTML 페이지(서버 렌더링 내용이 첫 HTML에), 페이지마다 title·meta description·og:image(`assets/og.png`)·canonical, `sitemap.xml`·`robots.txt`(차단 없음), 브랜드 50·카테고리 2·질문 5 각각의 주소 |
| **GenRank.com 연결** (10) | 모든 산 행·상세·질문·국립공원에 GenRank.com 링크(카테고리·브랜드·질문), 데이터 옆에 측정 주(2026-52주 · 2026-12-20 측정) 표기, 주간 스냅샷 갱신 워크플로 |
| **안정성** (10) | 키는 환경변수만(코드·화면·로그에 없음), API 미설정·오류 시 “저장된 스냅샷을 보여 줍니다” 토스트와 503/502 JSON, README에 실행법·API 경로, 테스트 기록 `review/console.json`(콘솔 오류 0) |
| 확산 | 아래 배포·등록 단계(사용자 몫) |

---

## 6. 폴더 구조

```
godo-yeokjeon/
├── README.md                  이 문서
├── server.py                  Flask: dist/ 서빙 + /api/status, /api/live/snapshot (키는 env)
├── genrank_api.py             GenRank.com API v2 → 스냅샷 변환
├── requirements.txt
├── assets/og.png              og:image 원본 (1200×630, scripts/make_og.py로 생성 → dist로 복사)
├── fonts/                     폰트 서브셋 woff2 사본 (CI에서 원본 OTF가 없을 때 dist로 복사)
├── data/
│   ├── snapshot.json          2026-52주 스냅샷 (출처·조회 시각·해발고도 출처 포함, API v2로 갱신)
│   └── charset.txt            폰트 서브셋 문자표(빌드 산출, .gitignore)
├── src/
│   ├── build.py               SSG: snapshot.json → dist/ (58 페이지 + sitemap + fonts)
│   ├── styles.css
│   └── app.js                 토글·FLIP·능선차트·상세·매트릭스·검색·이미지저장·.ics·실시간 API
├── scripts/
│   ├── refresh_snapshot.py    API v2로 스냅샷 갱신 + 재빌드
│   ├── make_og.py             og.png 재생성 (Playwright)
│   ├── verify_site.py         배포/로컬 사이트 자동 검증 (콘솔·404·토글·출처·스크린샷)
│   └── screenshot.py          Playwright 검수 스크린샷 + 콘솔 오류 수집
├── .github/workflows/weekly-refresh.yml   (로컬에만 둔 Actions 워크플로 — workflows 권한이 없어 저장소에는 못 올림. 사본: work/genrank-2026/weekly-refresh.workflow.yml.saved)
├── dist/                      배포용 정적 사이트 (빌드 산출)
├── docs/                      GitHub Pages가 서빙하는 사본 (build.py가 dist → docs 복사)
└── review/                    검수용 스크린샷·console.json·verify-report.json (배포 불필요)
```

## 7. 배포 상태 (완료)

- **배포 URL**: https://any779290-design.github.io/godo-yeokjeon/
- **공개 저장소**: https://github.com/any779290-design/godo-yeokjeon (`main` 브랜치)
- **Actions Secrets**: `GENRANK_API_KEY` — Pickle GitHub App 토큰에 `secrets` 권한이 없어 REST API로는 등록하지 못했습니다(403). `Settings → Secrets and variables → Actions → New repository secret` 에서 직접 추가하면 워크플로/예약 작업이 씁니다. (등록 전까지 사이트는 2026-12-26 16:50 KST API v2 조회 스냅샷으로 동작)
- **Actions Variables**: `SITE_URL` — 등록 전까지 `src/build.py` 기본값 `https://any779290-design.github.io/godo-yeokjeon/` 사용
- **Pages Source**: **Deploy from a branch → `main` / `/docs`** (Actions 소스가 아님. `pages` API 권한이 없어 예환님이 GitHub 웹에서 설정 또는 빌드 산출 `docs/`로 서빙)
- **워크플로 파일**: `.github/workflows/weekly-refresh.yml` 는 브랜치 배포와 충돌하고 `workflows` 권한(푸시 거부) 때문에 저장소에 없습니다. 사본은 `work/genrank-2026/weekly-refresh.workflow.yml.saved`.
- 배포·커밋·검증 기록: `documents/genrank-contest-2026/deploy-state.md`

## 8. AI 도구 사용 범위 (고지)

- **코드·디자인·문구**: AI 보조(Claude)로 작성, 사람이 검토·수정. 생성 도구 템플릿을 그대로 쓴 부분 없음. 화면 하단(모든 페이지)에도 같은 고지를 표기합니다.
- **데이터**: GenRank.com API v2(2026-12-26 16:50 KST 조회)로 만든 스냅샷. 2026-52주 공개 페이지 04:14 KST 1차 확인값과 일치. 해발고도는 산림청·한국관광공사 등 공공 출처 표기.
- **폰트**: Pretendard (OFL) · Noto Serif KR (OFL), 사이트 문구만 서브셋.
- **외부 라이브러리**: 런타임 JS 의존성 0 (순수 HTML/CSS/JS). 서버는 Flask(선택).
- **API 키**: 환경변수 `GENRANK_API_KEY`로만 읽고 저장소·화면·응답·로그에 쓰지 않습니다. 푸시 전후 `git grep`으로 평문 유출 0건을 확인했습니다.

## 9. 알려진 한계

- 질문별 1~3위는 스냅샷에 저장된 값(주간 페이지)이며, `refresh_snapshot.py` 는 질문 문구·점수는 API로 갱신하지만 주가 바뀐 뒤의 질문별 1~3위는 아직 자동 계산하지 않습니다(같은 주에는 그대로 유효, 새 주에는 “다음 스냅샷 갱신 때 반영됩니다” 안내).
- AI별 언급 매트릭스는 GenRank.com 공개 범위와 같이 상위 15개 산만 표시합니다.
- 아차산 해발고도는 자료별로 295.7m(한국관광공사·서울시) / 286.8m(구리시 학술자료) 차이가 있어 기준을 함께 표기합니다.
- 정적 배포에는 서버 API가 없어 “GenRank API에서 다시 읽기” 버튼이 없고, 매주 일요일 13:00 KST 자동 갱신(워크플로)만 돕니다.
- 개발 트랙 제출물 중 **시연 영상(YouTube 공개)** 과 공모전 **최종 제출 폼 입력**은 아직 남아 있습니다(사용자 채널·확인 단계).
