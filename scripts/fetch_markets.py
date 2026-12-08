#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch 80 global market indicators across 4 institutional categories with sparkline and 10Y history."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "market_indices.json"
KST = timezone(timedelta(hours=9))

YAHOO_INDICATORS = [
    # 1. Equities & AI (20)
    {"id": "sp500", "category": "equities_ai", "name": "S&P 500", "symbol": "^GSPC", "unit": "", "decimals": 2, "note": "500 large US companies · global return benchmark"},
    {"id": "nasdaq100", "category": "equities_ai", "name": "Nasdaq 100", "symbol": "^NDX", "unit": "", "decimals": 2, "note": "Global AI and big tech risk appetite"},
    {"id": "sox", "category": "equities_ai", "name": "PHLX Semi", "symbol": "^SOX", "unit": "", "decimals": 2, "note": "Global AI infrastructure and chip-cycle bellwether"},
    {"id": "dow", "category": "equities_ai", "name": "Dow Jones", "symbol": "^DJI", "unit": "", "decimals": 2, "note": "30 large US blue-chip industrials"},
    {"id": "russell2000", "category": "equities_ai", "name": "Russell 2000", "symbol": "^RUT", "unit": "", "decimals": 2, "note": "2,000 US small caps · domestic and rate sensitivity"},
    {"id": "stoxx50", "category": "equities_ai", "name": "Euro Stoxx 50", "symbol": "^STOXX50E", "unit": "", "decimals": 2, "note": "50 euro-area blue chips"},
    {"id": "ftse100", "category": "equities_ai", "name": "FTSE 100", "symbol": "^FTSE", "unit": "", "decimals": 2, "note": "UK large-cap equity benchmark"},
    {"id": "dax", "category": "equities_ai", "name": "DAX", "symbol": "^GDAXI", "unit": "", "decimals": 2, "note": "Germany 40 blue chips · European industrial core"},
    {"id": "nikkei", "category": "equities_ai", "name": "Nikkei 225", "symbol": "^N225", "unit": "", "decimals": 2, "note": "Japan benchmark index and yen carry channel"},
    {"id": "hsi", "category": "equities_ai", "name": "Hang Seng", "symbol": "^HSI", "unit": "", "decimals": 2, "note": "Hong Kong and greater-China tech flows"},
    {"id": "kospi", "category": "equities_ai", "name": "KOSPI", "symbol": "^KS11", "unit": "", "decimals": 2, "note": "South Korea main board · global memory & export proxy"},
    {"id": "nvda", "category": "equities_ai", "name": "Nvidia", "symbol": "NVDA", "unit": "$", "decimals": 2, "note": "Global AI accelerator and data center leader"},
    {"id": "aapl", "category": "equities_ai", "name": "Apple", "symbol": "AAPL", "unit": "$", "decimals": 2, "note": "On-device AI and global consumer ecosystem"},
    {"id": "msft", "category": "equities_ai", "name": "Microsoft", "symbol": "MSFT", "unit": "$", "decimals": 2, "note": "Cloud and enterprise AI software"},
    {"id": "googl", "category": "equities_ai", "name": "Alphabet", "symbol": "GOOGL", "unit": "$", "decimals": 2, "note": "Search, cloud, and frontier AI models"},
    {"id": "amzn", "category": "equities_ai", "name": "Amazon", "symbol": "AMZN", "unit": "$", "decimals": 2, "note": "AWS cloud infrastructure and global e-commerce"},
    {"id": "meta", "category": "equities_ai", "name": "Meta", "symbol": "META", "unit": "$", "decimals": 2, "note": "Digital ads and open-weight AI platforms"},
    {"id": "tsla", "category": "equities_ai", "name": "Tesla", "symbol": "TSLA", "unit": "$", "decimals": 2, "note": "Autonomy, robotics, and EV bellwether"},
    {"id": "tsm", "category": "equities_ai", "name": "TSMC", "symbol": "TSM", "unit": "$", "decimals": 2, "note": "World's largest AI & advanced logic foundry"},
    {"id": "avgo", "category": "equities_ai", "name": "Broadcom", "symbol": "AVGO", "unit": "$", "decimals": 2, "note": "Custom AI ASICs and networking silicon"},

    # 2. FX & Rates (20)
    {"id": "dxy", "category": "fx_rates", "name": "Dollar Index", "symbol": "DX-Y.NYB", "unit": "", "decimals": 2, "note": "US dollar against six major currencies · global liquidity gauge"},
    {"id": "eurusd", "category": "fx_rates", "name": "EUR/USD", "symbol": "EURUSD=X", "unit": "", "decimals": 4, "note": "World's most traded currency pair"},
    {"id": "usdjpy", "category": "fx_rates", "name": "USD/JPY", "symbol": "JPY=X", "unit": "", "decimals": 2, "note": "Japan policy and yen carry trade barometer"},
    {"id": "gbpusd", "category": "fx_rates", "name": "GBP/USD", "symbol": "GBPUSD=X", "unit": "", "decimals": 4, "note": "UK rates and sterling risk sentiment"},
    {"id": "usdcny", "category": "fx_rates", "name": "USD/CNY", "symbol": "CNY=X", "unit": "", "decimals": 4, "note": "China macro, trade, and PBOC fixing signal"},
    {"id": "usdkrw", "category": "fx_rates", "name": "USD/KRW", "symbol": "KRW=X", "unit": "", "decimals": 2, "note": "Asian export & foreign capital flow barometer"},
    {"id": "usdchf", "category": "fx_rates", "name": "USD/CHF", "symbol": "CHF=X", "unit": "", "decimals": 4, "note": "Swiss franc safe-haven currency gauge"},
    {"id": "audusd", "category": "fx_rates", "name": "AUD/USD", "symbol": "AUDUSD=X", "unit": "", "decimals": 4, "note": "Commodity and China-cycle proxy currency"},
    {"id": "usdcad", "category": "fx_rates", "name": "USD/CAD", "symbol": "CAD=X", "unit": "", "decimals": 4, "note": "North American trade and oil-linked currency"},
    {"id": "usdinr", "category": "fx_rates", "name": "USD/INR", "symbol": "INR=X", "unit": "", "decimals": 2, "note": "India growth and EM capital flow gauge"},
    {"id": "usdmxn", "category": "fx_rates", "name": "USD/MXN", "symbol": "MXN=X", "unit": "", "decimals": 4, "note": "Nearshoring and LatAm carry-trade barometer"},
    {"id": "usdbrl", "category": "fx_rates", "name": "USD/BRL", "symbol": "BRL=X", "unit": "", "decimals": 4, "note": "Brazil fiscal and commodity currency"},
    {"id": "us3m", "category": "fx_rates", "name": "US 3M Yield", "symbol": "^IRX", "unit": "%", "decimals": 2, "note": "Near-term Fed policy rate expectations"},
    {"id": "us5y", "category": "fx_rates", "name": "US 5Y Yield", "symbol": "^FVX", "unit": "%", "decimals": 2, "note": "Medium-term growth and Fed path pricing"},
    {"id": "us10y", "category": "fx_rates", "name": "US 10Y Yield", "symbol": "^TNX", "unit": "%", "decimals": 2, "note": "Global risk-free discount rate benchmark"},
    {"id": "us30y", "category": "fx_rates", "name": "US 30Y Yield", "symbol": "^TYX", "unit": "%", "decimals": 2, "note": "Long-run inflation and US fiscal supply gauge"},
    {"id": "tlt", "category": "fx_rates", "name": "US 20Y+ Bond", "symbol": "TLT", "unit": "$", "decimals": 2, "note": "Long-duration US Treasury ETF"},
    {"id": "ief", "category": "fx_rates", "name": "US 7-10Y Bond", "symbol": "IEF", "unit": "$", "decimals": 2, "note": "Intermediate US Treasury ETF"},
    {"id": "hyg", "category": "fx_rates", "name": "US High Yield", "symbol": "HYG", "unit": "$", "decimals": 2, "note": "Corporate credit stress and risk appetite ETF"},
    {"id": "lqd", "category": "fx_rates", "name": "US IG Corp", "symbol": "LQD", "unit": "$", "decimals": 2, "note": "Investment-grade corporate bond ETF"},

    # 3. Commodities (20)
    {"id": "gold", "category": "commodities", "name": "Gold", "symbol": "GC=F", "unit": "$", "decimals": 1, "note": "Safe-haven demand and inflation hedge (per oz)"},
    {"id": "silver", "category": "commodities", "name": "Silver", "symbol": "SI=F", "unit": "$", "decimals": 2, "note": "Precious and solar/industrial metal"},
    {"id": "platinum", "category": "commodities", "name": "Platinum", "symbol": "PL=F", "unit": "$", "decimals": 1, "note": "Auto-catalyst and precious metal"},
    {"id": "palladium", "category": "commodities", "name": "Palladium", "symbol": "PA=F", "unit": "$", "decimals": 1, "note": "Industrial catalyst metal"},
    {"id": "wti", "category": "commodities", "name": "WTI Crude", "symbol": "CL=F", "unit": "$", "decimals": 2, "note": "US benchmark crude oil · inflation & growth pulse"},
    {"id": "brent", "category": "commodities", "name": "Brent Crude", "symbol": "BZ=F", "unit": "$", "decimals": 2, "note": "Global seaborne oil benchmark"},
    {"id": "natgas", "category": "commodities", "name": "Natural Gas", "symbol": "NG=F", "unit": "$", "decimals": 3, "note": "Power generation, LNG, and AI data center energy"},
    {"id": "gasoline", "category": "commodities", "name": "RBOB Gas", "symbol": "RB=F", "unit": "$", "decimals": 3, "note": "US consumer fuel demand gauge"},
    {"id": "heating_oil", "category": "commodities", "name": "Heating Oil", "symbol": "HO=F", "unit": "$", "decimals": 3, "note": "Distillate and freight fuel benchmark"},
    {"id": "copper", "category": "commodities", "name": "Copper", "symbol": "HG=F", "unit": "$", "decimals": 2, "note": "Dr. Copper · global manufacturing & grid demand"},
    {"id": "aluminum", "category": "commodities", "name": "Aluminum", "symbol": "ALI=F", "unit": "$", "decimals": 2, "note": "Lightweighting, packaging, and power-intensive metal"},
    {"id": "uranium", "category": "commodities", "name": "Uranium ETF", "symbol": "URA", "unit": "$", "decimals": 2, "note": "Nuclear power & AI baseload energy proxy"},
    {"id": "steel", "category": "commodities", "name": "Steel ETF", "symbol": "SLX", "unit": "$", "decimals": 2, "note": "Global construction and heavy industry proxy"},
    {"id": "corn", "category": "commodities", "name": "Corn", "symbol": "ZC=F", "unit": "", "decimals": 2, "note": "Global grain and biofuel feedstock benchmark"},
    {"id": "wheat", "category": "commodities", "name": "Wheat", "symbol": "ZW=F", "unit": "", "decimals": 2, "note": "Global food security and Black Sea supply gauge"},
    {"id": "soybeans", "category": "commodities", "name": "Soybeans", "symbol": "ZS=F", "unit": "", "decimals": 2, "note": "Agri-trade and China import demand proxy"},
    {"id": "coffee", "category": "commodities", "name": "Coffee", "symbol": "KC=F", "unit": "", "decimals": 2, "note": "Soft commodity and climate supply gauge"},
    {"id": "sugar", "category": "commodities", "name": "Sugar", "symbol": "SB=F", "unit": "", "decimals": 2, "note": "Global sweetener and ethanol crop benchmark"},
    {"id": "cotton", "category": "commodities", "name": "Cotton", "symbol": "CT=F", "unit": "", "decimals": 2, "note": "Apparel and textile demand indicator"},
    {"id": "bcom", "category": "commodities", "name": "Bloomberg Cmdty", "symbol": "DJP", "unit": "", "decimals": 2, "note": "Broad energy, metals, and agriculture index (BCOM proxy)"},

    # 4. Crypto & Sentiment (19 Yahoo + 1 CNN Fear & Greed = 20)
    {"id": "btc", "category": "crypto_sentiment", "name": "Bitcoin", "symbol": "BTC-USD", "unit": "$", "decimals": 0, "note": "Digital gold · global liquidity & risk appetite"},
    {"id": "eth", "category": "crypto_sentiment", "name": "Ethereum", "symbol": "ETH-USD", "unit": "$", "decimals": 1, "note": "Smart contracts and DeFi settlement layer"},
    {"id": "sol", "category": "crypto_sentiment", "name": "Solana", "symbol": "SOL-USD", "unit": "$", "decimals": 2, "note": "High-throughput layer-1 ecosystem"},
    {"id": "xrp", "category": "crypto_sentiment", "name": "XRP", "symbol": "XRP-USD", "unit": "$", "decimals": 3, "note": "Cross-border payments and regulatory sensitivity"},
    {"id": "bnb", "category": "crypto_sentiment", "name": "BNB", "symbol": "BNB-USD", "unit": "$", "decimals": 2, "note": "Global exchange ecosystem token"},
    {"id": "ada", "category": "crypto_sentiment", "name": "Cardano", "symbol": "ADA-USD", "unit": "$", "decimals": 3, "note": "Proof-of-stake layer-1 network"},
    {"id": "doge", "category": "crypto_sentiment", "name": "Dogecoin", "symbol": "DOGE-USD", "unit": "$", "decimals": 4, "note": "Retail sentiment and meme-liquidity gauge"},
    {"id": "avax", "category": "crypto_sentiment", "name": "Avalanche", "symbol": "AVAX-USD", "unit": "$", "decimals": 2, "note": "Institutional tokenization & subnet chain"},
    {"id": "link", "category": "crypto_sentiment", "name": "Chainlink", "symbol": "LINK-USD", "unit": "$", "decimals": 2, "note": "On-chain oracle and RWA infrastructure"},
    {"id": "dot", "category": "crypto_sentiment", "name": "Polkadot", "symbol": "DOT-USD", "unit": "$", "decimals": 2, "note": "Cross-chain interoperability protocol"},
    {"id": "ltc", "category": "crypto_sentiment", "name": "Litecoin", "symbol": "LTC-USD", "unit": "$", "decimals": 2, "note": "Legacy proof-of-work payments token"},
    {"id": "mstr", "category": "crypto_sentiment", "name": "MicroStrategy", "symbol": "MSTR", "unit": "$", "decimals": 2, "note": "Listed Bitcoin treasury leverage proxy"},
    {"id": "vix", "category": "crypto_sentiment", "name": "VIX", "symbol": "^VIX", "unit": "", "decimals": 2, "note": "Expected 30-day S&P 500 volatility"},
    {"id": "vxn", "category": "crypto_sentiment", "name": "Nasdaq VIX", "symbol": "^VXN", "unit": "", "decimals": 2, "note": "Implied volatility of Nasdaq 100 tech stocks"},
    {"id": "vvix", "category": "crypto_sentiment", "name": "VVIX", "symbol": "^VVIX", "unit": "", "decimals": 2, "note": "Volatility of VIX · tail-risk hedging demand"},
    {"id": "move", "category": "crypto_sentiment", "name": "MOVE Index", "symbol": "^MOVE", "unit": "", "decimals": 2, "note": "US Treasury bond market volatility gauge"},
    {"id": "acwi", "category": "crypto_sentiment", "name": "MSCI ACWI", "symbol": "ACWI", "unit": "$", "decimals": 2, "note": "47 developed and emerging equity markets"},
    {"id": "msci_em", "category": "crypto_sentiment", "name": "MSCI EM", "symbol": "EEM", "unit": "$", "decimals": 2, "note": "Emerging-market risk appetite (ETF)"},
    {"id": "rsp", "category": "crypto_sentiment", "name": "S&P Equal Wt", "symbol": "RSP", "unit": "$", "decimals": 2, "note": "US market breadth beyond mega-cap tech"},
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
        "category": "crypto_sentiment",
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


def fetch_one(ind: dict, existing: dict) -> dict:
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
    return item


def main() -> int:
    existing = {}
    if OUT_PATH.exists():
        try:
            old = json.loads(OUT_PATH.read_text(encoding="utf-8"))
            existing = {x["id"]: x for x in old.get("items", [])}
        except Exception:
            pass

    with ThreadPoolExecutor(max_workers=8) as pool:
        items = list(pool.map(lambda ind: fetch_one(ind, existing), YAHOO_INDICATORS))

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
