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
    {"id": "kospi", "group": "local", "name": "KOSPI", "symbol": "^KS11", "unit": "", "decimals": 2, "note": "Benchmark index of the Korea Exchange main board"},
    {"id": "kosdaq", "group": "local", "name": "KOSDAQ", "symbol": "^KQ11", "unit": "", "decimals": 2, "note": "Korea's technology and growth-stock index"},
    {"id": "usdkrw", "group": "local", "name": "USD/KRW", "symbol": "KRW=X", "unit": " KRW", "decimals": 2, "note": "Key variable for foreign flows and import prices"},
    {"id": "samsung", "group": "local", "name": "Samsung Elec", "symbol": "005930.KS", "unit": " KRW", "decimals": 0, "note": "Korea's largest company by market cap · chips and handsets"},
    {"id": "skhynix", "group": "local", "name": "SK Hynix", "symbol": "000660.KS", "unit": " KRW", "decimals": 0, "note": "Core HBM memory supplier and AI chip bellwether"},
    {"id": "gold", "group": "local", "name": "Gold", "symbol": "GC=F", "unit": "$", "decimals": 1, "note": "Safe-haven demand and inflation hedge (per troy ounce)"},
    {"id": "silver", "group": "global", "name": "Silver", "symbol": "SI=F", "unit": "$", "decimals": 2, "note": "Industrial metal and precious metal combined"},
    {"id": "wti", "group": "global", "name": "WTI Crude", "symbol": "CL=F", "unit": "$", "decimals": 2, "note": "Core global energy and inflation variable"},
    {"id": "copper", "group": "global", "name": "Copper", "symbol": "HG=F", "unit": "$", "decimals": 2, "note": "Dr. Copper · leading indicator for global manufacturing"},
    {"id": "sp500", "group": "global", "name": "S&P 500", "symbol": "^GSPC", "unit": "", "decimals": 2, "note": "500 large US companies · global return benchmark"},
    {"id": "nasdaq100", "group": "global", "name": "Nasdaq 100", "symbol": "^NDX", "unit": "", "decimals": 2, "note": "Global AI and big tech risk appetite"},
    {"id": "russell2000", "group": "global", "name": "Russell 2000", "symbol": "^RUT", "unit": "", "decimals": 2, "note": "2,000 US small caps · domestic demand and rate sensitivity"},
    {"id": "dow", "group": "global", "name": "Dow Jones", "symbol": "^DJI", "unit": "", "decimals": 2, "note": "30 large US blue chips"},
    {"id": "sox", "group": "global", "name": "PHLX Semiconductor", "symbol": "^SOX", "unit": "", "decimals": 2, "note": "Global AI infrastructure and IT-cycle leading indicator"},
    {"id": "nvda", "group": "global", "name": "Nvidia", "symbol": "NVDA", "unit": "$", "decimals": 2, "note": "Global AI accelerator and data center leader"},
    {"id": "tsla", "group": "global", "name": "Tesla", "symbol": "TSLA", "unit": "$", "decimals": 2, "note": "Autonomy, robotics, and EV bellwether"},
    {"id": "aapl", "group": "global", "name": "Apple", "symbol": "AAPL", "unit": "$", "decimals": 2, "note": "On-device AI and global consumer platform"},
    {"id": "msft", "group": "global", "name": "Microsoft", "symbol": "MSFT", "unit": "$", "decimals": 2, "note": "Cloud and enterprise AI software"},
    {"id": "us10y", "group": "global", "name": "US 10Y Yield", "symbol": "^TNX", "unit": "%", "decimals": 2, "note": "The discount rate behind global asset valuations"},
    {"id": "us30y", "group": "global", "name": "US 30Y Yield", "symbol": "^TYX", "unit": "%", "decimals": 2, "note": "Sensitive to long-run inflation and US fiscal health"},
    {"id": "dxy", "group": "global", "name": "Dollar Index", "symbol": "DX-Y.NYB", "unit": "", "decimals": 2, "note": "Dollar against six major currencies · liquidity gauge"},
    {"id": "usdjpy", "group": "global", "name": "USD/JPY", "symbol": "JPY=X", "unit": "", "decimals": 2, "note": "Japan policy and yen carry trade barometer"},
    {"id": "vix", "group": "global", "name": "VIX", "symbol": "^VIX", "unit": "", "decimals": 2, "note": "Expected 30-day S&P 500 volatility"},
    {"id": "btc", "group": "global", "name": "Bitcoin", "symbol": "BTC-USD", "unit": "$", "decimals": 0, "note": "Digital gold · global risk-appetite gauge"},
    {"id": "eth", "group": "global", "name": "Ethereum", "symbol": "ETH-USD", "unit": "$", "decimals": 1, "note": "Smart contracts and the altcoin ecosystem"},
    {"id": "sol", "group": "global", "name": "Solana", "symbol": "SOL-USD", "unit": "$", "decimals": 2, "note": "High-throughput layer-1 blockchain gauge"},
    {"id": "xrp", "group": "global", "name": "XRP", "symbol": "XRP-USD", "unit": "$", "decimals": 3, "note": "Cross-border payments and regulation-sensitive token"},
    {"id": "stoxx50", "group": "global", "name": "Euro Stoxx 50", "symbol": "^STOXX50E", "unit": "", "decimals": 2, "note": "50 euro-area blue chips"},
    {"id": "nikkei", "group": "global", "name": "Nikkei 225", "symbol": "^N225", "unit": "", "decimals": 2, "note": "Japan's benchmark index and yen carry channel"},
    {"id": "hsi", "group": "global", "name": "Hang Seng", "symbol": "^HSI", "unit": "", "decimals": 2, "note": "Hong Kong and greater-China big tech flows"},
    {"id": "acwi", "group": "global", "name": "MSCI ACWI", "symbol": "ACWI", "unit": "", "decimals": 2, "note": "47 developed and emerging markets in one ETF"},
    {"id": "msci_em", "group": "global", "name": "MSCI EM", "symbol": "EEM", "unit": "", "decimals": 2, "note": "Emerging-market risk asset flows (ETF)"},
    {"id": "bcom", "group": "global", "name": "Bloomberg Commodity", "symbol": "DJP", "unit": "", "decimals": 2, "note": "Energy, metals, and agriculture inflation pressure (BCOM proxy)"},
]

RATING_EN = {
    "extreme fear": "Extreme Fear",
    "fear": "Fear",
    "neutral": "Neutral",
    "greed": "Greed",
    "extreme greed": "Extreme Greed",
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
    rating_en = RATING_EN.get(rating, rating)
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
        "name": "Fear & Greed",
        "symbol": "CNN F&G",
        "unit": "",
        "decimals": 1,
        "note": f"CNN market sentiment gauge · currently '{rating_en}' ({score})",
        "price": score,
        "change": diff,
        "change_pct": pct,
        "badge": rating_en,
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
