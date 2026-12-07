#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch 15 key global, Korean, commodity, and sentiment indicators with sparkline series."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "market_indices.json"
KST = timezone(timedelta(hours=9))

YAHOO_INDICATORS = [
    {"id": "kospi", "group": "local", "name": "코스피", "symbol": "^KS11", "unit": "", "decimals": 2, "note": "한국 유가증권시장 대표 지수"},
    {"id": "kosdaq", "group": "local", "name": "코스닥", "symbol": "^KQ11", "unit": "", "decimals": 2, "note": "한국 기술 · 성장주 중심 지수"},
    {"id": "usdkrw", "group": "local", "name": "원/달러 환율", "symbol": "KRW=X", "unit": "원", "decimals": 2, "note": "외국인 수급 · 수입 물가 핵심 변수"},
    {"id": "samsung", "group": "local", "name": "삼성전자", "symbol": "005930.KS", "unit": "원", "decimals": 0, "note": "국내 시가총액 1위 · 반도체 · 스마트폰 대표주"},
    {"id": "skhynix", "group": "local", "name": "SK하이닉스", "symbol": "000660.KS", "unit": "원", "decimals": 0, "note": "글로벌 HBM 메모리 핵심 · AI 반도체 대장주"},
    {"id": "gold", "group": "local", "name": "국제 금", "symbol": "GC=F", "unit": "$", "decimals": 1, "note": "안전자산 선호 · 인플레 헤지 (트로이온스)"},
    {"id": "silver", "group": "global", "name": "국제 은", "symbol": "SI=F", "unit": "$", "decimals": 2, "note": "산업재 + 귀금속 복합 지표"},
    {"id": "wti", "group": "global", "name": "WTI 원유", "symbol": "CL=F", "unit": "$", "decimals": 2, "note": "글로벌 에너지 · 인플레이션 핵심 변수"},
    {"id": "copper", "group": "global", "name": "국제 구리", "symbol": "HG=F", "unit": "$", "decimals": 2, "note": "닥터 코퍼 · 글로벌 제조업 경기 선행지표"},
    {"id": "sp500", "group": "global", "name": "S&P 500", "symbol": "^GSPC", "unit": "", "decimals": 2, "note": "미국 우량 500개 기업 · 글로벌 수익률 기준점"},
    {"id": "nasdaq100", "group": "global", "name": "나스닥 100", "symbol": "^NDX", "unit": "", "decimals": 2, "note": "글로벌 AI · 빅테크 위험선호 모멘텀"},
    {"id": "russell2000", "group": "global", "name": "러셀 2000", "symbol": "^RUT", "unit": "", "decimals": 2, "note": "미국 중소형주 2,000개 · 내수 · 금리 민감도 지표"},
    {"id": "dow", "group": "global", "name": "다우존스", "symbol": "^DJI", "unit": "", "decimals": 2, "note": "미국 전통 우량 30개 기업 대표 지수"},
    {"id": "sox", "group": "global", "name": "필라델피아 반도체", "symbol": "^SOX", "unit": "", "decimals": 2, "note": "글로벌 AI 인프라 · IT 경기 선행 지표"},
    {"id": "nvda", "group": "global", "name": "엔비디아", "symbol": "NVDA", "unit": "$", "decimals": 2, "note": "글로벌 AI 가속기 · 데이터센터 대장주"},
    {"id": "tsla", "group": "global", "name": "테슬라", "symbol": "TSLA", "unit": "$", "decimals": 2, "note": "자율주행 · 로보틱스 · 전기차 대표주"},
    {"id": "aapl", "group": "global", "name": "애플", "symbol": "AAPL", "unit": "$", "decimals": 2, "note": "온디바이스 AI · 글로벌 소비 플랫폼"},
    {"id": "msft", "group": "global", "name": "마이크로소프트", "symbol": "MSFT", "unit": "$", "decimals": 2, "note": "클라우드 · 엔터프라이즈 AI 소프트웨어"},
    {"id": "us10y", "group": "global", "name": "미국 10Y 금리", "symbol": "^TNX", "unit": "%", "decimals": 2, "note": "전 세계 자산 가치 산정 기준 할인율"},
    {"id": "us30y", "group": "global", "name": "미국 30Y 금리", "symbol": "^TYX", "unit": "%", "decimals": 2, "note": "장기 인플레 · 미국 재정건전성 민감 금리"},
    {"id": "dxy", "group": "global", "name": "달러 인덱스", "symbol": "DX-Y.NYB", "unit": "", "decimals": 2, "note": "주요 6개국 통화 대비 달러 가치 · 유동성 척도"},
    {"id": "usdjpy", "group": "global", "name": "엔/달러 환율", "symbol": "JPY=X", "unit": "엔", "decimals": 2, "note": "일본 통화정책 · 엔 캐리 트레이드 핵심 지표"},
    {"id": "vix", "group": "global", "name": "VIX 공포지수", "symbol": "^VIX", "unit": "", "decimals": 2, "note": "S&P 500 향후 30일 변동성 기대치"},
    {"id": "btc", "group": "global", "name": "비트코인", "symbol": "BTC-USD", "unit": "$", "decimals": 0, "note": "디지털 금 · 글로벌 유동성 위험선호 바로미터"},
    {"id": "eth", "group": "global", "name": "이더리움", "symbol": "ETH-USD", "unit": "$", "decimals": 1, "note": "스마트컨트랙트 · 알트코인 생태계 대표"},
    {"id": "sol", "group": "global", "name": "솔라나", "symbol": "SOL-USD", "unit": "$", "decimals": 2, "note": "고속 레이어1 블록체인 주요 지표"},
    {"id": "xrp", "group": "global", "name": "리플 (XRP)", "symbol": "XRP-USD", "unit": "$", "decimals": 3, "note": "국경 간 결제 · 규제 이슈 민감 주요 코인"},
    {"id": "stoxx50", "group": "global", "name": "유로스톡스 50", "symbol": "^STOXX50E", "unit": "", "decimals": 2, "note": "유로존 대표 우량 50개 기업 지수"},
    {"id": "nikkei", "group": "global", "name": "닛케이 225", "symbol": "^N225", "unit": "", "decimals": 2, "note": "일본 대표 지수 · 엔 캐리 트레이드 창구"},
    {"id": "hsi", "group": "global", "name": "항셍 지수", "symbol": "^HSI", "unit": "", "decimals": 2, "note": "홍콩 · 중화권 빅테크 자금 흐름 지표"},
    {"id": "acwi", "group": "global", "name": "MSCI ACWI", "symbol": "ACWI", "unit": "", "decimals": 2, "note": "선진·신흥 47개국 전 세계 증시 흐름 (ETF)"},
    {"id": "msci_em", "group": "global", "name": "MSCI 신흥국", "symbol": "EEM", "unit": "", "decimals": 2, "note": "비미국 신흥시장 위험자산 자금 확산 (ETF)"},
    {"id": "bcom", "group": "global", "name": "블룸버그 원자재", "symbol": "DJP", "unit": "", "decimals": 2, "note": "에너지·금속·농산물 인플레 압력 (BCOM 추종)"},
]

RATING_KO = {
    "extreme fear": "극단적 공포",
    "fear": "공포",
    "neutral": "중립",
    "greed": "탐욕",
    "extreme greed": "극단적 탐욕",
}


def fetch_quote(symbol: str) -> tuple[float | None, float | None, list[float], list[list]]:
    q = urllib.parse.quote(symbol, safe="")
    url_1y = f"https://query1.finance.yahoo.com/v8/finance/chart/{q}?range=1y&interval=1d"
    req = urllib.request.Request(url_1y, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    result = data["chart"]["result"][0]
    meta = result["meta"]
    price = meta.get("regularMarketPrice")
    timestamps = result.get("timestamp") or []
    raw_closes = result.get("indicators", {}).get("quote", [{}])[0].get("close") or []
    daily = []
    for ts, c in zip(timestamps, raw_closes):
        if c is not None:
            d_str = datetime.fromtimestamp(int(ts), KST).strftime("%Y-%m-%d")
            daily.append([d_str, round(float(c), 4)])
    closes = [p[1] for p in daily]
    prev = closes[-2] if len(closes) >= 2 else meta.get("chartPreviousClose")
    series = closes[-14:]
    if price is not None and (not series or abs(series[-1] - float(price)) > 1e-6):
        series = (series + [round(float(price), 4)])[-14:]

    # Also fetch 10-year weekly history for 5Y / 10Y trend tabs
    older = []
    try:
        url_10y = f"https://query1.finance.yahoo.com/v8/finance/chart/{q}?range=10y&interval=1wk"
        req10 = urllib.request.Request(url_10y, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req10, timeout=10) as resp10:
            d10 = json.loads(resp10.read().decode("utf-8"))
        r10 = d10["chart"]["result"][0]
        ts10 = r10.get("timestamp") or []
        cl10 = r10.get("indicators", {}).get("quote", [{}])[0].get("close") or []
        first_daily = daily[0][0] if daily else "9999-99-99"
        for ts, c in zip(ts10, cl10):
            if c is not None:
                d_str = datetime.fromtimestamp(int(ts), KST).strftime("%Y-%m-%d")
                if d_str < first_daily:
                    older.append([d_str, round(float(c), 4)])
    except Exception:
        pass

    return price, prev, series, older + daily


def fetch_fear_greed() -> dict:
    url = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Accept": "application/json",
            "Referer": "https://edition.cnn.com/",
        },
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    fg = data["fear_and_greed"]
    score = round(float(fg["score"]), 1)
    prev = float(fg.get("previous_close") or score)
    rating = str(fg.get("rating") or "").lower()
    rating_ko = RATING_KO.get(rating, rating)
    diff = round(score - prev, 1)
    pct = round((diff / prev) * 100.0, 2) if prev else 0.0
    hist = data.get("fear_and_greed_historical", {}).get("data") or []
    history = [
        [datetime.fromtimestamp(float(p["x"]) / 1000.0, KST).strftime("%Y-%m-%d"), round(float(p["y"]), 1)]
        for p in hist if "x" in p and "y" in p
    ]
    series = [p[1] for p in history[-14:]]
    return {
        "id": "fear_greed",
        "group": "local",
        "name": "공포·탐욕 지수",
        "symbol": "CNN F&G",
        "unit": "",
        "decimals": 1,
        "note": f"CNN 시장 심리 지표 · 현재 '{rating_ko}' 구간 ({score}점)",
        "price": score,
        "change": diff,
        "change_pct": pct,
        "badge": rating_ko,
        "rating": rating,
        "series": series,
        "history": history,
    }


def main() -> int:
    existing = {}
    if OUT_PATH.exists():
        try:
            old = json.loads(OUT_PATH.read_text(encoding="utf-8"))
            existing = {x["id"]: x for x in old.get("items", [])}
        except Exception:
            pass

    items = []
    for ind in YAHOO_INDICATORS:
        item = dict(ind)
        try:
            price, prev, series, history = fetch_quote(ind["symbol"])
            if price is not None:
                item["price"] = round(float(price), ind["decimals"])
                if prev:
                    diff = float(price) - float(prev)
                    pct = (diff / float(prev)) * 100.0
                    item["change"] = round(diff, ind["decimals"])
                    item["change_pct"] = round(pct, 2)
                else:
                    item["change"] = 0.0
                    item["change_pct"] = 0.0
                item["series"] = series
                item["history"] = history
            else:
                raise ValueError("missing price")
        except Exception as exc:
            print(f"[warn] {ind['name']} ({ind['symbol']}): {exc}")
            old_item = existing.get(ind["id"], {})
            item["price"] = old_item.get("price")
            item["change"] = old_item.get("change", 0.0)
            item["change_pct"] = old_item.get("change_pct", 0.0)
            item["series"] = old_item.get("series", [])
            item["history"] = old_item.get("history", [])
        items.append(item)

    try:
        items.append(fetch_fear_greed())
    except Exception as exc:
        print(f"[warn] CNN F&G: {exc}")
        if "fear_greed" in existing:
            items.append(existing["fear_greed"])

    now_kst = datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")
    payload = {"updated_at": now_kst, "items": items}
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"updated {OUT_PATH} ({len(items)} items) at {now_kst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
