#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Global Free Magazine — 매일 1편 자동 발행 스크립트.

1) 국내외 테크·경제 RSS 에서 최근 헤드라인을 모으고
2) Gemini(gemini-2.5-flash) REST API 로 한국어 분석 글을 작성해
3) posts/YYYY-MM-DD-{slug}.md 로 저장합니다.

환경변수
    GEMINI_API_KEY   필수. 없으면 아무 것도 하지 않고 정상 종료합니다.
    GEMINI_MODEL     선택. 기본 gemini-2.5-flash
    FORCE            "1" 이면 오늘자 글이 있어도 새로 생성합니다.

워크플로에서는 GITHUB_OUTPUT 에 created=true/false 를 남겨
커밋·배포 단계가 이어서 실행될지 판단합니다.
"""

from __future__ import annotations

import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

KST = timezone(timedelta(hours=9))
BASE_DIR = Path(__file__).resolve().parent.parent
POSTS_DIR = BASE_DIR / "posts"
CONFIG = json.loads((BASE_DIR / "config.json").read_text(encoding="utf-8"))
CATEGORY_NAMES = [c["name"] for c in CONFIG.get("categories", [])]

API_KEY = (os.environ.get("GEMINI_API_KEY") or "").strip()
_RAW_MODEL = (os.environ.get("GEMINI_MODEL") or "").strip()
MODEL = "gemini-3.5-flash-lite" if _RAW_MODEL in ("", "gemini-2.5-flash") else _RAW_MODEL
FORCE = os.environ.get("FORCE", "").strip() == "1"
API_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
)
USER_AGENT = (
    "Mozilla/5.0 (compatible; GlobalFreeMagazineBot/1.0; +https://hyunmyung7728-alt.github.io/global-free-magazine/)"
)

FEEDS = [
    ("BBC Business", "https://feeds.bbci.co.uk/news/business/rss.xml"),
    ("BBC Tech", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
    ("CNBC Finance", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664"),
    ("CNBC Tech", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=19854910"),
    ("MIT Tech Review", "https://www.technologyreview.com/feed/"),
    ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/technology-lab"),
    ("The Hacker News", "https://feeds.feedburner.com/TheHackersNews"),
    ("Bloomberg Markets", "https://feeds.bloomberg.com/markets/news.rss"),
    ("Financial Times", "https://www.ft.com/rss/home"),
    ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories"),
]

REQUIRED_SECTIONS = ["핵심 요약", "시장 및 산업에 미치는 시사점", "개인과 투자자가 주목할 포인트", "한줄평"]

SYSTEM_PROMPT = """당신은 한국어 테크·경제 인사이트 블로그 'Global Free Magazine'의 수석 에디터입니다.
독자는 바쁜 일상 속에서도 글로벌 기술과 자본의 흐름을 읽고 싶어 하는 개인 투자자·직장인입니다. 뭉뚱그린 일반론 대신 구체적인 기업명, 정책, 밸류체인 인과관계를 짚습니다.

글쓰기 원칙:
- 사실과 해석을 엄격히 구분합니다. 출처에 나온 구체적 기업명·제품명·수치·기관명을 정확히 반영하되, 출처에 없는 수치나 인용·날짜는 절대 지어내지 않습니다.
- 특정 종목의 매수·매도 시점을 권하지 않습니다. 투자 권유가 아니라 판단의 틀과 반대 시나리오(리스크)를 함께 제시합니다.
- 문장은 짧고 명확하게. 한 문단은 3~5문장. 뻔한 서론("AI가 발전하고 있습니다")과 번역투를 피하고, 첫 문장에서 핵심 쟁점을 바로 던집니다.
- 소제목은 반드시 다음 네 가지를 이 순서대로 씁니다: '## 핵심 요약', '## 시장 및 산업에 미치는 시사점', '## 개인과 투자자가 주목할 포인트', '## 한줄평'
- '핵심 요약'은 굵은 글씨를 섞은 불릿 4개, '시장 및 산업에 미치는 시사점'은 수혜 구조와 압박·리스크 구조를 대비해 서술, '개인과 투자자가 주목할 포인트'는 앞으로 확인할 구체적 지표·일정 체크포인트가 포함된 불릿 4~5개, '한줄평'은 인용문(>) 한 줄로 씁니다.
- 특히 '한줄평'은 '거대한 파도', '화려한 돛대', '빛이 드리운다' 같은 비유적·문학적 미사여구를 절대 쓰지 말고, 핵심 팩트와 실질적 영향만 직설적으로 요약한 한 문장으로 작성합니다. 말투는 글쓴이가 직접 판단을 정리하듯 '~인 것 같습니다', '~해 보입니다' 같은 담백한 개인 의견 어조(큰따옴표 없이)를 유지합니다.
- 본문 전체 분량은 공백 포함 2,200~3,200자입니다. 참고한 주요 외신·매체명(예: BBC, CNBC, MIT Tech Review 등)을 문맥 속에 자연스럽게 언급해 신뢰도를 높입니다.
- 제목은 25~45자, 클릭을 부르되 낚시는 아닌 분석적 제목입니다.
- body 는 마크다운입니다. 표(table)와 코드블록은 쓰지 마세요."""


def log(message: str) -> None:
    print(message, flush=True)


def github_output(key: str, value: str) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(f"{key}={value}\n")


def step_summary(text: str) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(text.rstrip() + "\n")


def http_get(url: str, timeout: int = 25) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def parse_feed_date(text: str) -> datetime | None:
    text = (text or "").strip()
    if not text:
        return None
    try:
        dt = parsedate_to_datetime(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (TypeError, ValueError):
        pass
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(text, fmt)
            return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt
        except ValueError:
            continue
    return None


def strip_tags(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def load_saveticker_headlines(max_age_hours: int = 16) -> list[dict]:
    path = Path(__file__).resolve().parent.parent / "data" / "saveticker_headlines.json"
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        updated_raw = payload.get("updated_at", "")
        updated_dt = datetime.fromisoformat(updated_raw.replace("Z", "+00:00"))
        if (datetime.now(timezone.utc) - updated_dt) > timedelta(hours=max_age_hours):
            return []
        items = payload.get("items", [])
        results: list[dict] = []
        for it in items[:8]:
            title = (it.get("title") or "").strip()
            if not title:
                continue
            src = (it.get("source") or "SAVE").strip()
            results.append(
                {
                    "source": f"SAVE · {src}" if not src.startswith("SAVE") else src,
                    "title": title,
                    "link": (it.get("link") or "https://saveticker.com/news").strip(),
                    "published": (it.get("published") or "").strip(),
                    "excerpt": (it.get("excerpt") or "").strip()[:600],
                }
            )
        if results:
            log(f"  · 세이브티커(SAVE) 브리핑 {len(results)}건 반영")
        return results
    except Exception as exc:
        log(f"  · 세이브티커(SAVE) 파일 읽기 실패: {exc}")
        return []


def collect_headlines(max_age_hours: int = 16) -> list[dict]:
    now = datetime.now(timezone.utc)
    save_items = load_saveticker_headlines(max_age_hours=max_age_hours)
    collected: list[dict] = []
    seen_titles: set[str] = {re.sub(r"\W+", "", x["title"].lower())[:40] for x in save_items}

    for source, url in FEEDS:
        try:
            raw = http_get(url)
            root = ET.fromstring(raw)
        except (urllib.error.URLError, TimeoutError, ET.ParseError, OSError) as exc:
            log(f"  · RSS 수집 실패 [{source}] {exc}")
            continue

        entries = []
        for item in root.iter("item"):
            entries.append(
                (
                    item.findtext("title"),
                    item.findtext("link"),
                    item.findtext("pubDate") or item.findtext("date"),
                    item.findtext("description"),
                )
            )
        if not entries:  # Atom
            ns = {"a": "http://www.w3.org/2005/Atom"}
            for entry in root.findall(".//a:entry", ns):
                link_el = entry.find("a:link[@rel='alternate']", ns)
                if link_el is None:
                    link_el = entry.find("a:link", ns)
                entries.append(
                    (
                        entry.findtext("a:title", default="", namespaces=ns),
                        link_el.get("href") if link_el is not None else "",
                        entry.findtext("a:updated", default="", namespaces=ns),
                        entry.findtext("a:summary", default="", namespaces=ns),
                    )
                )

        for title, link, date_text, desc in entries:
            title = strip_tags(title or "")
            if not title or len(title) < 8:
                continue
            key = re.sub(r"\W+", "", title.lower())[:60]
            if key in seen_titles:
                continue
            published = parse_feed_date(date_text or "")
            if published and (now - published) > timedelta(hours=max_age_hours):
                continue
            seen_titles.add(key)
            collected.append(
                {
                    "source": source,
                    "title": title,
                    "link": (link or "").strip(),
                    "published": published.astimezone(KST).strftime("%m-%d %H:%M") if published else "",
                    "excerpt": strip_tags(desc or "")[:600],
                    "sort": published or now - timedelta(hours=47),
                }
            )

    collected.sort(key=lambda item: item["sort"], reverse=True)
    log(f"  · 헤드라인 {len(collected)}건 수집 (최근 {max_age_hours}시간)")

    # 한 매체가 목록을 독점하지 않도록 매체별 라운드로빈으로 섞습니다.
    by_source: dict[str, list[dict]] = {}
    for item in collected:
        by_source.setdefault(item["source"], []).append(item)
    queues = [by_source[name][:6] for name, _ in FEEDS if name in by_source]
    mixed: list[dict] = list(save_items)
    while queues and len(mixed) < 22:
        for queue in queues:
            if queue and len(mixed) < 22:
                mixed.append(queue.pop(0))
        queues = [queue for queue in queues if queue]
    return mixed


def build_prompt(headlines: list[dict]) -> str:
    lines = []
    for idx, item in enumerate(headlines, 1):
        lines.append(
            f"{idx}. [{item['source']}] {item['title']}"
            + (f" ({item['published']})" if item["published"] else "")
            + (f"\n   요약: {item['excerpt']}" if item["excerpt"] else "")
            + (f"\n   링크: {item['link']}" if item["link"] else "")
        )
    headline_block = "\n".join(lines) if lines else "(수집된 헤드라인이 없습니다. 최근 산업 구조 변화 중 한 가지 주제를 직접 골라 쓰세요.)"
    categories = " / ".join(CATEGORY_NAMES) if CATEGORY_NAMES else "AI · 테크 / 글로벌 경제 / 시장 분석"

    recent_titles = existing_titles()[:6]
    recent_block = "\n".join(f"- {t}" for t in recent_titles) if recent_titles else "(없음)"

    return f"""최근 이미 발행된 글 (이 주제들과 겹치지 않는 새로운 이슈를 고르세요):
{recent_block}

오늘의 최신 후보 헤드라인입니다 (최신순·매체별 혼합):

{headline_block}

위 목록 중 **가장 최근(오늘·방금 올라온)에 화제가 되고 독자·투자자의 조회수와 관심이 높을 만한 핫한 주제 하나**를 우선 골라 분석 글 한 편을 쓰세요.
단순 뉴스 요약이 아니라 '왜 지금 이것이 핫한가 → 산업·시장에 어떤 변화가 오는가 → 무엇을 지켜볼 것인가'의 순서로 전개하세요.
특정 기사의 문장을 그대로 옮기지 말고, 여러 헤드라인을 관통하는 하나의 논점으로 재구성하세요.
확인할 수 없는 수치는 쓰지 말고, 필요하면 '업계 추정'처럼 불확실성을 표시하세요.

category 는 다음 중 하나만: {categories}

아래 JSON 형식으로만 답하세요.
{{
  "title": "분석적 제목 (25~45자, 따옴표나 콜론 남용 금지)",
  "slug": "영문 소문자-하이픈-슬러그 (3~6단어)",
  "category": "{CATEGORY_NAMES[0] if CATEGORY_NAMES else 'AI · 테크'}",
  "summary": "목록에 노출될 2문장 요약 (120~170자)",
  "tags": ["태그1", "태그2", "태그3", "태그4"],
  "cover_theme": "security | ai-software | datacenter | semiconductor | economy-trade | mobile-ai 중 가장 어울리는 1개",
  "image_prompt": "Editorial tech/business magazine photography representing this specific article topic, 16:9 widescreen, cinematic studio lighting, ultra sharp, no text, no words, no letters",
  "body": "마크다운 본문 (## 핵심 요약 ... ## 시장 및 산업에 미치는 시사점 ... ## 개인과 투자자가 주목할 포인트 ... ## 한줄평 포함)"
}}"""


def call_gemini(prompt: str, attempt: int = 1) -> dict | None:
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.85,
            "maxOutputTokens": 8192,
            "responseMimeType": "application/json",
        },
    }
    request = urllib.request.Request(
        f"{API_URL}?key={API_KEY}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "ignore")[:400]
        log(f"  · Gemini HTTP {exc.code}: {detail}")
        if exc.code in (429, 500, 503) and attempt < 3:
            wait = 15 * attempt
            log(f"  · {wait}초 후 재시도 ({attempt + 1}/3)")
            time.sleep(wait)
            return call_gemini(prompt, attempt + 1)
        return None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        log(f"  · Gemini 호출 실패: {exc}")
        if attempt < 3:
            time.sleep(10 * attempt)
            return call_gemini(prompt, attempt + 1)
        return None

    try:
        parts = body["candidates"][0]["content"]["parts"]
        text = "".join(part.get("text", "") for part in parts)
    except (KeyError, IndexError, TypeError):
        log(f"  · 예상하지 못한 응답 구조: {json.dumps(body, ensure_ascii=False)[:400]}")
        return None

    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.S)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
    log("  · JSON 파싱 실패")
    return None


def normalize_title(title: str) -> str:
    return re.sub(r"[^0-9a-z가-힣]+", "", (title or "").lower())


def validate(data: dict) -> tuple[bool, str]:
    if not isinstance(data, dict):
        return False, "응답이 객체가 아닙니다"
    title = str(data.get("title") or "").strip()
    body = str(data.get("body") or "").strip()
    category = str(data.get("category") or "").strip()
    summary = str(data.get("summary") or "").strip()

    if not (10 <= len(title) <= 90):
        return False, f"제목 길이 부적절({len(title)}자)"
    if category not in CATEGORY_NAMES:
        return False, f"카테고리 불일치: {category}"
    if not (40 <= len(summary) <= 260):
        return False, f"요약 길이 부적절({len(summary)}자)"
    if len(body) < 900:
        return False, f"본문이 짧습니다({len(body)}자)"
    missing = [s for s in REQUIRED_SECTIONS if s not in body]
    if missing:
        return False, f"필수 소제목 누락: {', '.join(missing)}"
    if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", str(data.get("slug") or "")):
        return False, "slug 형식 오류"
    return True, ""


def existing_titles() -> list[str]:
    titles = []
    for path in POSTS_DIR.glob("*.md"):
        try:
            head = path.read_text(encoding="utf-8")[:600]
        except OSError:
            continue
        match = re.search(r"^title:\s*(.+)$", head, re.M)
        if match:
            titles.append(normalize_title(match.group(1).strip().strip("'\"")))
    return titles


def recent_images(limit: int = 1000) -> set[str]:
    used: set[str] = set()
    for p in sorted(POSTS_DIR.glob("*.md"), reverse=True)[:limit]:
        try:
            head = p.read_text(encoding="utf-8")[:700]
        except OSError:
            continue
        m = re.search(r'^image:\s*["\']?([^"\'\n]+)', head, re.M)
        if m and m.group(1).strip():
            used.add(m.group(1).strip())
        else:
            used.add(f"/assets/covers/{p.stem}.png")
    return used


def generate_cover_image(image_prompt: str, out_path: Path) -> bool:
    if not API_KEY or not image_prompt:
        return False
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent?key={API_KEY}"
    body = json.dumps({
        "contents": [{"parts": [{"text": image_prompt}]}],
        "generationConfig": {"responseModalities": ["IMAGE"]},
    }).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            res = json.loads(resp.read().decode("utf-8"))
        for cand in res.get("candidates", []):
            for part in cand.get("content", {}).get("parts", []):
                inline = part.get("inlineData") or part.get("inline_data")
                if inline and inline.get("data"):
                    import base64
                    out_path.parent.mkdir(parents=True, exist_ok=True)
                    out_path.write_bytes(base64.b64decode(inline["data"]))
                    log(f"  · 전용 커버 이미지 생성 완료: {out_path.name}")
                    return True
    except Exception as exc:
        log(f"  · 전용 커버 이미지 생성 건너뜀 ({exc})")
    return False


def write_post(data: dict, today: datetime) -> Path:
    slug = str(data["slug"]).strip()[:60].strip("-")
    stem = f"{today.strftime('%Y-%m-%d')}-{slug}"
    path = POSTS_DIR / f"{stem}.md"
    title = str(data["title"]).strip().replace('"', "'")
    summary = str(data["summary"]).strip().replace("\n", " ")
    tags = [str(t).strip() for t in (data.get("tags") or [])][:6]
    body = str(data["body"]).strip()

    COVER_MAP = {
        "security": "/assets/covers/2026-12-07-ai-cryptography-vulnerability-security-market.png",
        "ai-software": "/assets/covers/2026-12-07-ai-agent-software-pricing.png",
        "datacenter": "/assets/covers/2026-12-06-ai-capex-liquidity-2027.png",
        "semiconductor": "/assets/covers/2026-12-05-hbm-memory-contract-cycle.png",
        "economy-trade": "/assets/covers/2026-12-04-tariffs-supply-chain-korea.png",
        "mobile-ai": "/assets/covers/2026-12-03-ondevice-ai-data-sovereignty.png",
    }
    cover_file = BASE_DIR / "assets" / "covers" / f"{stem}.png"
    image_prompt = str(data.get("image_prompt") or "").strip()
    if generate_cover_image(image_prompt, cover_file):
        image_path = f"/assets/covers/{stem}.png"
    else:
        used = recent_images(1000)
        cover_theme = str(data.get("cover_theme") or "").strip().lower()
        pool_dir = BASE_DIR / "assets" / "covers" / "pool"
        pool_themed = [f"/assets/covers/pool/{p.name}" for p in sorted(pool_dir.glob(f"{cover_theme}-*.png"))] if pool_dir.exists() and cover_theme else []
        pool_all = [f"/assets/covers/pool/{p.name}" for p in sorted(pool_dir.glob("*.png"))] if pool_dir.exists() else []
        root_all = [f"/assets/covers/{p.name}" for p in sorted((BASE_DIR / "assets" / "covers").glob("*.png"))]
        candidates = [c for c in (pool_themed + pool_all + root_all) if c not in used]
        if candidates:
            image_path = candidates[0]
        else:
            preferred = COVER_MAP.get(cover_theme, "")
            image_path = preferred if (preferred and preferred not in used) else "/assets/covers/2026-12-07-ai-agent-software-pricing.png"

    frontmatter = [
        "---",
        f'title: "{title}"',
        f"date: {today.strftime('%Y-%m-%d %H:%M')}",
        f"category: {data['category']}",
        f'summary: "{summary}"',
        f"tags: [{', '.join(tags)}]",
        f'image: "{image_path}"',
        "featured: false",
        "---",
        "",
    ]
    path.write_text("\n".join(frontmatter) + body + "\n", encoding="utf-8")
    return path


def main() -> int:
    if not API_KEY:
        log("GEMINI_API_KEY 가 없습니다. 자동 발행을 건너뜁니다.")
        log("GitHub 저장소 → Settings → Secrets and variables → Actions 에서 GEMINI_API_KEY 를 추가하면 매일 07:00(KST)에 글이 발행됩니다.")
        github_output("created", "false")
        step_summary("### 자동 발행 건너뜀\n\n`GEMINI_API_KEY` 시크릿이 없습니다. 저장소 Settings → Secrets 에 추가하면 다음 실행부터 글이 생성됩니다.")
        return 0

    today = datetime.now(KST)
    POSTS_DIR.mkdir(exist_ok=True)

    if not FORCE:
        today_posts = sorted(POSTS_DIR.glob(f"{today.strftime('%Y-%m-%d')}-*.md"))
        if len(today_posts) >= 2:
            log(f"오늘({today.strftime('%Y-%m-%d')}) 글이 이미 {len(today_posts)}편 있습니다. 건너뜁니다.")
            github_output("created", "false")
            step_summary(f"### 오늘 글 이미 {len(today_posts)}편 발행됨\n\n`{today_posts[-1].name}`")
            return 0
        is_am = today.hour < 12
        for p in today_posts:
            m = re.search(r"^date:\s*\d{4}-\d{2}-\d{2}\s+(\d{2}):\d{2}", p.read_text(encoding="utf-8")[:500], re.M)
            if m:
                post_is_am = int(m.group(1)) < 12
                if post_is_am == is_am:
                    slot = "오전" if is_am else "오후"
                    log(f"오늘 {slot} 글이 이미 있습니다({p.name}). 건너뜁니다.")
                    github_output("created", "false")
                    step_summary(f"### 오늘 {slot} 글 이미 발행됨\n\n`{p.name}`")
                    return 0

    log("1) RSS 헤드라인 수집")
    headlines = collect_headlines()
    prompt = build_prompt(headlines)

    data = None
    for attempt in range(2):
        log(f"2) Gemini 글 생성 시도 {attempt + 1}/2")
        candidate = call_gemini(prompt if attempt == 0 else prompt + "\n\n이전 응답이 형식에 맞지 않았습니다. 네 소제목을 정확히 포함하고 JSON 만 출력하세요.")
        if not candidate:
            continue
        ok, reason = validate(candidate)
        if ok:
            data = candidate
            break
        log(f"  · 검증 실패: {reason}")

    if not data:
        log("글 생성에 실패했습니다. 오늘은 발행하지 않습니다.")
        github_output("created", "false")
        step_summary("### 자동 발행 실패\n\nGemini 응답을 받지 못했거나 형식 검증을 통과하지 못했습니다. 실행 로그를 확인하세요.")
        return 0

    # 중복 제목 방지
    new_title = normalize_title(data["title"])
    for old in existing_titles():
        if old == new_title or (len(old) > 12 and (old in new_title or new_title in old)):
            log(f"유사한 제목의 글이 이미 있습니다: {data['title']}")
            github_output("created", "false")
            step_summary("### 중복 제목으로 건너뜀\n\n" + data["title"])
            return 0

    path = write_post(data, today)
    rel = path.relative_to(BASE_DIR)
    log(f"3) 저장 완료: {rel} ({len(data['body'])}자)")
    github_output("created", "true")
    github_output("title", data["title"])
    step_summary(
        "### 새 글 발행\n\n"
        f"- **{data['title']}**\n"
        f"- 카테고리: {data['category']}\n"
        f"- 파일: `{rel}`\n"
        f"- 분량: {len(data['body'])}자"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
