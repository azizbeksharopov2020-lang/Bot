from __future__ import annotations

import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query

from app.indicators import calculate_market_analysis, calculate_signal
from app.market_data import MarketDataError, get_ohlcv

load_dotenv()
APP_NAME = os.getenv("APP_NAME", "Trading Bot")


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title=APP_NAME,
    description="Crypto, Forex and stock market scanner with educational technical analysis and paper trading.",
    version="0.2.0",
    lifespan=lifespan,
)


@app.get("/")
async def home():
    return {
        "name": APP_NAME,
        "status": "running",
        "markets": ["crypto", "forex", "stocks"],
        "paper_trading": True,
        "real_trading_enabled": False,
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/markets")
async def markets():
    return {
        "crypto_examples": ["BTC/USDT", "ETH/USDT"],
        "forex_examples": ["EURUSD=X", "GBPUSD=X", "USDJPY=X"],
        "stocks_examples": ["AAPL", "MSFT", "NVDA"],
        "supported_markets": ["crypto", "forex", "stocks"],
    }


@app.get("/quote/{market}/{symbol:path}")
async def quote(market: str, symbol: str, timeframe: str = Query("1h")):
    try:
        candles = await get_ohlcv(market, symbol, timeframe)
        if not candles:
            raise MarketDataError("Provider returned no candles.")
        return {"market": market, "symbol": symbol, "timeframe": timeframe, "latest": candles[-1], "candles": candles[-100:]}
    except MarketDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/signal/{market}/{symbol:path}")
async def signal(market: str, symbol: str, timeframe: str = Query("1h")):
    try:
        candles = await get_ohlcv(market, symbol, timeframe)
        result = calculate_signal(candles)
        return {"market": market, "symbol": symbol, "timeframe": timeframe, **result, "mode": "paper"}
    except MarketDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/analysis/{market}/{symbol:path}")
async def analysis(market: str, symbol: str, timeframe: str = Query("1h")):
    """Indicator-based trend, momentum and support/resistance estimate."""
    try:
        candles = await get_ohlcv(market, symbol, timeframe)
        result = calculate_market_analysis(candles)
        return {"market": market, "symbol": symbol, "timeframe": timeframe, **result}
    except MarketDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
