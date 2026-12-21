from __future__ import annotations

import asyncio
from typing import Any

import ccxt
import yfinance as yf


class MarketDataError(Exception):
    """Raised when a market-data provider cannot return usable data."""


FOREX_SYMBOLS = [
    "EURUSD=X", "GBPUSD=X", "USDJPY=X", "GBPJPY=X", "USDCHF=X",
    "USDCAD=X", "AUDUSD=X", "NZDUSD=X", "EURGBP=X", "EURJPY=X",
    "EURCHF=X", "EURCAD=X", "EURAUD=X", "EURNZD=X", "GBPCHF=X",
    "GBPCAD=X", "GBPAUD=X", "GBPNZD=X", "AUDJPY=X", "AUDCAD=X",
    "AUDCHF=X", "AUDNZD=X", "CADJPY=X", "CADCHF=X", "CHFJPY=X",
    "NZDJPY=X", "NZDCAD=X", "NZDCHF=X", "USDSGD=X", "USDHKD=X",
    "USDMXN=X", "USDZAR=X", "USDTRY=X", "USDSEK=X", "USDNOK=X",
    "USDDKK=X", "USDPLN=X", "USDHUF=X", "USDCZK=X", "USDINR=X",
    "USDCNH=X"
]

STOCK_SYMBOLS = [
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "BRK-B", "LLY",
    "AVGO", "JPM", "V", "XOM", "TSLA", "UNH", "WMT", "MA", "COST",
    "PG", "JNJ", "HD", "ORCL", "ABBV", "BAC", "KO", "NFLX", "CRM",
    "CVX", "MRK", "AMD", "PEP", "ADBE", "TMO", "LIN", "ACN", "MCD",
    "CSCO", "ABT", "WFC", "DHR", "QCOM", "INTU", "TXN", "PM", "IBM",
    "GE", "CAT", "AMAT", "DIS", "NOW", "UBER", "PFE", "GS", "ISRG",
    "SPGI", "RTX", "LOW", "NEE", "BKNG", "COP", "HON", "UNP", "BA",
    "PLTR", "SHOP", "ARM", "MU", "PANW", "SNPS", "KLAC", "INTC",
    "T", "VZ", "NKE", "UPS", "DE", "MDLZ", "C", "AXP", "BLK"
]


async def get_market_universe() -> dict[str, Any]:
    """Return a broad discoverable market list; availability depends on providers."""
    def _crypto_symbols() -> list[str]:
        exchange = ccxt.binance({"enableRateLimit": True})
        markets = exchange.load_markets()
        symbols = []
        for symbol, market in markets.items():
            if market.get("active") and market.get("spot") and market.get("quote") == "USDT":
                symbols.append(symbol)
        return sorted(set(symbols))

    try:
        crypto = await asyncio.to_thread(_crypto_symbols)
        crypto_error = None
    except Exception as exc:
        crypto = ["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT"]
        crypto_error = str(exc)

    return {
        "crypto": crypto,
        "forex": FOREX_SYMBOLS,
        "stocks": STOCK_SYMBOLS,
        "gold": ["XAUUSD=X", "GC=F"],
        "counts": {"crypto": len(crypto), "forex": len(FOREX_SYMBOLS), "stocks": len(STOCK_SYMBOLS), "gold": 2},
        "provider_note": "Ro'yxat ma'lumot provayderlari qamroviga bog'liq. Forex va aksiyalar ro'yxati kengaytiriladigan kuzatuv to'plamidir.",
        "crypto_provider_warning": crypto_error,
    }


async def get_crypto_ohlcv(symbol: str, timeframe: str = "1h", limit: int = 100) -> list[dict[str, Any]]:
    def _fetch() -> list[dict[str, Any]]:
        exchange = ccxt.binance({"enableRateLimit": True})
        rows = exchange.fetch_ohlcv(symbol.upper(), timeframe=timeframe, limit=limit)
        return [
            {"time": row[0], "open": row[1], "high": row[2], "low": row[3], "close": row[4], "volume": row[5]}
            for row in rows
        ]

    try:
        return await asyncio.to_thread(_fetch)
    except Exception as exc:
        raise MarketDataError(f"Crypto provider error: {exc}") from exc


async def get_yahoo_ohlcv(symbol: str, period: str = "3mo", interval: str = "1h") -> list[dict[str, Any]]:
    def _fetch() -> list[dict[str, Any]]:
        ticker = yf.Ticker(symbol.upper())
        frame = ticker.history(period=period, interval=interval, auto_adjust=False)
        if frame.empty:
            raise MarketDataError(f"No market data found for symbol: {symbol}")
        result = []
        for timestamp, row in frame.iterrows():
            result.append({
                "time": int(timestamp.timestamp() * 1000),
                "open": float(row["Open"]),
                "high": float(row["High"]),
                "low": float(row["Low"]),
                "close": float(row["Close"]),
                "volume": float(row.get("Volume", 0) or 0),
            })
        return result

    try:
        return await asyncio.to_thread(_fetch)
    except MarketDataError:
        raise
    except Exception as exc:
        raise MarketDataError(f"Yahoo Finance provider error: {exc}") from exc


async def get_ohlcv(market: str, symbol: str, timeframe: str = "1h") -> list[dict[str, Any]]:
    market = market.lower()
    if market == "crypto":
        return await get_crypto_ohlcv(symbol, timeframe)
    if market == "gold":
        if symbol.upper() not in ("XAUUSD=X", "GC=F"):
            raise MarketDataError("Gold symbol must be XAUUSD=X or GC=F.")
        if timeframe not in ("1m", "5m", "15m", "30m", "1h", "1d"):
            raise MarketDataError("Unsupported timeframe.")
        period = "5d" if timeframe in ("1m", "5m") else "1mo"
        return await get_yahoo_ohlcv(symbol, period=period, interval=timeframe)
    if market in ("forex", "stocks"):
        if timeframe not in ("1m", "5m", "15m", "30m", "1h", "1d"):
            raise MarketDataError("Unsupported timeframe.")
        if timeframe in ("1m", "5m"):
            period = "5d"
        elif timeframe in ("15m", "30m", "1h"):
            period = "1mo" if market == "forex" else "3mo"
        else:
            period = "1mo" if market == "forex" else "3mo"
        return await get_yahoo_ohlcv(symbol, period=period, interval=timeframe)
    raise MarketDataError("Market must be one of: crypto, forex, stocks")
