# fonts/ — 폰트 서브셋 사본 (woff2)

사이트가 쓰는 글자만 추려낸 서브셋입니다. `src/build.py`가 원본 폰트(`Pretendard-*.otf`, `NotoSerifCJKkr-Regular.ttf`)가
있는 곳에서는 다시 서브셋해 이 폴더를 갱신하고, GitHub Actions처럼 원본이 없는 곳에서는 이 폴더의 파일을
`dist/assets/fonts/`로 복사합니다.

| 파일 | 원본 | 라이선스 |
|---|---|---|
| Pretendard-*.woff2 | Pretendard (길형진, https://github.com/orioncactus/pretendard) | SIL Open Font License 1.1 |
| NotoSerifCJKkr-Regular.woff2 | Noto Serif KR (Google / Adobe) | SIL Open Font License 1.1 |

사이트 문구(HTML·JS·CSS)에 나온 글자만 들어 있습니다.
