from __future__ import annotations

import asyncio
from typing import Any

from app.indicators import calculate_early_warning
from app.market_data import MarketDataError, get_market_universe, get_ohlcv


async def scan_market_universe(market: str = "all", concurrency: int = 5) -> dict[str, Any]:
    """Scan the available symbol universe for early-warning setups."""
    universe = await get_market_universe()
    selected = ["crypto", "forex", "stocks"] if market == "all" else [market]
    if any(item not in ("crypto", "forex", "stocks") for item in selected):
        raise ValueError("market qiymati all, crypto, forex yoki stocks bo'lishi kerak.")

    semaphore = asyncio.Semaphore(concurrency)

    async def scan_one(category: str, symbol: str) -> dict[str, Any]:
        async with semaphore:
            try:
                candles = await asyncio.wait_for(get_ohlcv(category, symbol, "1m"), timeout=25)
                warning = calculate_early_warning(candles)
                return {
                    "market": category,
                    "symbol": symbol,
                    **warning,
                }
            except (MarketDataError, ValueError, asyncio.TimeoutError) as exc:
                return {
                    "market": category,
                    "symbol": symbol,
                    "status": "DATA_UNAVAILABLE",
                    "error": str(exc) or "Ma'lumot olish vaqti tugadi.",
                }
            except Exception as exc:
                return {
                    "market": category,
                    "symbol": symbol,
                    "status": "DATA_UNAVAILABLE",
                    "error": str(exc),
                }

    jobs = [
        scan_one(category, symbol)
        for category in selected
        for symbol in universe.get(category, [])
    ]
    results = await asyncio.gather(*jobs)
    alerts = [item for item in results if item.get("status") in ("WATCH_UP", "WATCH_DOWN")]
    alerts.sort(key=lambda item: int(item.get("setup_strength", "0/5").split("/")[0]), reverse=True)
    unavailable = sum(item.get("status") == "DATA_UNAVAILABLE" for item in results)
    return {
        "market_scope": selected,
        "symbols_checked": len(results) - unavailable,
        "symbols_requested": len(results),
        "unavailable": unavailable,
        "alerts_count": len(alerts),
        "alerts": alerts,
        "scan_note": "Faqat mavjud 1 daqiqalik ma'lumotlar tahlil qilindi. Bu signallar kafolat emas. Provayder limitlari sabab ayrim instrumentlar o'tkazib yuborilishi mumkin.",
        "mode": "alerts_only_no_real_orders",
    }
