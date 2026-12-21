from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.indicators import calculate_early_warning, calculate_market_analysis
from app.market_data import MarketDataError, get_market_universe, get_ohlcv

load_dotenv()
APP_NAME = os.getenv("APP_NAME", "Trading Bot")
BASE_DIR = Path(__file__).resolve().parent.parent

app = FastAPI(
    title=APP_NAME,
    description="Single-selected-instrument market analysis and early-warning alerts; no trading.",
    version="0.5.0",
)


app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/", include_in_schema=False)
async def home():
    return FileResponse(BASE_DIR / "index.html")


@app.get("/health")
async def health():
    return {"status": "ok", "analysis_only": True, "trading_enabled": False}


@app.get("/markets")
async def markets():
    return await get_market_universe()


@app.get("/universe")
async def universe():
    """Return instrument choices; analysis runs only for the symbol selected by the user."""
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

