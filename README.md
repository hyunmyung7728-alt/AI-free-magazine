# Global Free Magazine

AI · 글로벌 경제 · 테크 인사이트를 매일 두 번(06:00 · 17:00) 정리하는 정적 블로그입니다.
The Hacker News 류의 2단 뉴스 피드 레이아웃을 한국어 본문에 맞게 다듬었습니다.

- 사이트: <https://hyunmyung7728-alt.github.io/global-free-magazine/>
- 글 원본: `posts/*.md`
- 빌드: `python3 scripts/build.py` → `_site/`
- 배포: GitHub Actions → GitHub Pages (`.github/workflows/deploy.yml`)
- 자동 발행: 매일 06:00 · 17:00 KST (`.github/workflows/auto-post.yml` + Gemini API)

## 처음 설정 (GitHub 웹에서 한 번만)

1. **Pages 켜기** — Settings → Pages → Build and deployment → Source: **GitHub Actions**
2. **Gemini 키 등록** — Settings → Secrets and variables → Actions → New repository secret
   - 이름: `GEMINI_API_KEY`
   - 값: <https://aistudio.google.com/apikey> 에서 발급한 API 키
   - 키가 없어도 사이트는 정상 동작하며, 자동 발행만 건너뜁니다.
3. (선택) Actions → **Daily auto post** → Run workflow 로 첫 글을 바로 생성해 볼 수 있습니다.

## 글 쓰기

`posts/` 에 마크다운 파일을 추가하고 `main` 에 푸시하면 자동으로 배포됩니다.

```markdown
---
title: "글 제목"
date: 2026-12-07 08:00
category: AI · 테크
summary: "목록과 검색 결과에 노출될 2문장 요약"
tags: [태그1, 태그2]
image: ""        # 비우면 카테고리 색상의 SVG 커버가 자동 생성됩니다
featured: false  # true 면 사이드바 '인기 글' 상단에 노출
---

## 핵심 요약
...

## 시장 및 산업에 미치는 시사점
...

## 개인과 투자자가 주목할 포인트
...

## 한줄평
> ...
```

지원 문법: 제목, 문단, 목록, 굵게/기울임, 링크, 이미지, 인용, 구분선, 표, 코드블록.
파일 이름이 곧 URL(`/posts/{파일명}/`)이 되므로 `날짜-슬러그.md` 형식을 권장합니다.

## 설정 (`config.json`)

| 키 | 설명 |
| --- | --- |
| `site_title` / `site_tagline` | 헤더에 표시되는 이름과 부제 |
| `site_description` | 사이트 설명(검색·SNS 미리보기) |
| `base_url` | 공개 주소. 커스텀 도메인 연결 시 이 값을 바꿉니다 |
| `base_path` | 하위 경로. `global-free-magazine` 저장소는 `/global-free-magazine`, 커스텀 도메인은 `""` |
| `adsense_client` | AdSense 승인 후 `ca-pub-...` 입력 (비우면 광고 없음) |
| `adsense_slot_sidebar` / `adsense_slot_article` | 광고 단위 슬롯 ID (선택) |
| `contact_email` | 문의·개인정보처리방침에 표시되는 이메일 |
| `categories` | 카테고리 이름·슬러그·색상 |

AdSense 승인 후 `adsense_client` 를 채우면 광고 스크립트와 `ads.txt` 가 자동으로 생성됩니다.
`ads.txt` 는 승인 후 하루 이틀 안에 반영되며, Search Console / AdSense 에서 사이트를 다시 확인하면 됩니다.

## 구조

```
config.json               사이트 설정
posts/                    글 원본 (마크다운 + frontmatter)
assets/                   CSS, 기본 커버, 파비콘
scripts/build.py          표준 라이브러리만 쓰는 정적 사이트 생성기
scripts/generate_post.py  Gemini + RSS 자동 발행
.github/workflows/        배포(deploy.yml), 자동 발행(auto-post.yml)
```

## 로컬 미리보기

```bash
python3 scripts/build.py
python3 -m http.server -d _site 8000
# http://localhost:8000/global-free-magazine/  ← base_path 때문에 하위 경로로 열립니다
```

로컬에서 루트로 열고 싶으면 `config.json` 의 `base_path` 를 임시로 `""` 로 바꿔 빌드하세요.

## 운영 원칙

- 사실과 해석을 구분하고, 확인되지 않은 수치는 추정임을 밝힙니다.
- 특정 종목의 매수·매도 시점을 권하지 않습니다. 모든 글은 정보 제공 목적입니다.
- 광고·제휴는 편집과 분리해 표시합니다.
