from __future__ import annotations

import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query

from app.indicators import calculate_early_warning, calculate_market_analysis, calculate_signal
from app.market_data import MarketDataError, get_market_universe, get_ohlcv
from app.scanner import scan_market_universe

load_dotenv()
APP_NAME = os.getenv("APP_NAME", "Trading Bot")


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title=APP_NAME,
    description="Multi-market scanner with technical analysis, early-warning alerts and paper trading.",
    version="0.4.0",
    lifespan=lifespan,
)


@app.get("/")
async def home():
    return {"name": APP_NAME, "status": "running", "markets": ["crypto", "forex", "stocks"],
            "paper_trading": True, "real_trading_enabled": False, "docs": "/docs"}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/markets")
async def markets():
    return await get_market_universe()


@app.get("/universe")
async def universe():
    """Return the current broad symbol universe available to the scanner."""
    return await get_market_universe()


@app.get("/quote/{market}/{symbol:path}")
async def quote(market: str, symbol: str, timeframe: str = Query("1h")):
    try:
        candles = await get_ohlcv(market, symbol, timeframe)
        if not candles:
            raise MarketDataError("Provider returned no candles.")
        return {"market": market, "symbol": symbol, "timeframe": timeframe,
                "latest": candles[-1], "candles": candles[-100:]}
    except MarketDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/signal/{market}/{symbol:path}")
async def signal(market: str, symbol: str, timeframe: str = Query("1h")):
    try:
        candles = await get_ohlcv(market, symbol, timeframe)
        return {"market": market, "symbol": symbol, "timeframe": timeframe,
                **calculate_signal(candles), "mode": "paper"}
    except MarketDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/analysis/{market}/{symbol:path}")
async def analysis(market: str, symbol: str, timeframe: str = Query("1h")):
    try:
        candles = await get_ohlcv(market, symbol, timeframe)
        return {"market": market, "symbol": symbol, "timeframe": timeframe,
                **calculate_market_analysis(candles)}
    except MarketDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/early-warning/{market}/{symbol:path}")
async def early_warning(market: str, symbol: str):
    """Check 1-minute candles for early signs of a possible move in the next 5-15 minutes."""
    try:
        candles = await get_ohlcv(market, symbol, "1m")
        return {"market": market, "symbol": symbol, **calculate_early_warning(candles)}
    except MarketDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/scan")
async def scan(market: str = Query("all", description="all, crypto, forex yoki stocks")):
    """Scan available markets for early-warning setups; does not place orders."""
    try:
        return await scan_market_universe(market.lower())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
