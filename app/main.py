from __future__ import annotations

import asyncio
import logging
import os
import time
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query

from app.indicators import calculate_early_warning, calculate_market_analysis, calculate_signal
from app.market_data import MarketDataError, get_market_universe, get_ohlcv
from app.scanner import scan_market_universe
from app.telegram_notify import send_telegram_message

load_dotenv()
APP_NAME = os.getenv("APP_NAME", "Trading Bot")
logger = logging.getLogger("trading_bot")
_last_alert_sent: dict[str, float] = {}


def telegram_is_configured() -> bool:
    return bool(os.getenv("TELEGRAM_BOT_TOKEN", "").strip() and os.getenv("TELEGRAM_CHAT_ID", "").strip())


async def automatic_scan_loop() -> None:
    """Scan repeatedly and send deduplicated alerts; never places trades."""
    interval = max(300, int(os.getenv("SCAN_INTERVAL_SECONDS", "300")))
    while True:
        try:
            result = await scan_market_universe("all")
            alerts = result.get("alerts", [])
            now = time.monotonic()
            fresh_alerts = []
            for alert in alerts:
                key = f'{alert.get("market")}:{alert.get("symbol")}:{alert.get("status")}'
                previous = _last_alert_sent.get(key, 0)
                if now - previous >= 1800:
                    fresh_alerts.append(alert)
                    _last_alert_sent[key] = now

            if fresh_alerts:
                lines = [
                    "📊 TRADING BOT — YANGI SIGNAL",
                    "Bozor: barcha mavjud bozorlar",
                    "Eslatma: bu ehtimoliy signal, kafolat emas. Bot real savdo qilmaydi.",
                    "",
                ]
                for item in fresh_alerts[:12]:
                    direction = "📈 EHTIMOLIY O'SISH" if item.get("status") == "WATCH_UP" else "📉 EHTIMOLIY PASAYISH"
                    lines.append(
                        f'{direction}\n{item.get("market", "").upper()} | {item.get("symbol")}\n'
                        f"Kuch: {item.get('setup_strength', '—')} | Kuzatuv: 5–15 daqiqa"
                    )
                    lines.append("")
                if len(fresh_alerts) > 12:
                    lines.append(f"Yana {len(fresh_alerts) - 12} ta signal bor. Dashboarddagi skanerni tekshiring.")
                await send_telegram_message("\n".join(lines))
            logger.info("Automatic scan finished: %s checked, %s alerts", result.get("symbols_checked"), len(alerts))
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Automatic market scan failed")
        await asyncio.sleep(interval)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = None
    if telegram_is_configured():
        task = asyncio.create_task(automatic_scan_loop())
    yield
    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title=APP_NAME,
    description="Multi-market scanner with technical analysis, early-warning alerts and paper trading.",
    version="0.5.0",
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
        "telegram_alerts_configured": telegram_is_configured(),
        "automatic_scan_interval_seconds": max(300, int(os.getenv("SCAN_INTERVAL_SECONDS", "300"))),
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "ok", "telegram_alerts_configured": telegram_is_configured()}


@app.get("/telegram/status")
async def telegram_status():
    return {
        "configured": telegram_is_configured(),
        "automatic_alerts": telegram_is_configured(),
        "message": "Telegram sozlamalari tayyor." if telegram_is_configured()
        else "Render Environment ga TELEGRAM_BOT_TOKEN va TELEGRAM_CHAT_ID kiriting.",
    }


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
