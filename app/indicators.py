from __future__ import annotations

from typing import Any


def calculate_signal(candles: list[dict[str, Any]]) -> dict[str, Any]:
    closes = [float(candle["close"]) for candle in candles if candle.get("close") is not None]
    if len(closes) < 30:
        raise ValueError("At least 30 candles are required to calculate a signal.")

    def sma(values: list[float], length: int) -> float:
        return sum(values[-length:]) / length

    def rsi(values: list[float], length: int = 14) -> float:
        changes = [values[i] - values[i - 1] for i in range(1, len(values))]
        recent = changes[-length:]
        gains = sum(change for change in recent if change > 0) / length
        losses = sum(-change for change in recent if change < 0) / length
        if losses == 0:
            return 100.0
        relative_strength = gains / losses
        return 100 - (100 / (1 + relative_strength))

    fast = sma(closes, 9)
    slow = sma(closes, 21)
    current_rsi = rsi(closes)

    if fast > slow and 45 <= current_rsi <= 68:
        action = "BUY"
        explanation = "Short moving average is above the long moving average and RSI is not overbought."
    elif fast < slow and 32 <= current_rsi <= 55:
        action = "SELL"
        explanation = "Short moving average is below the long moving average and RSI is not oversold."
    else:
        action = "HOLD"
        explanation = "The indicators do not show a clear entry condition."

    return {
        "action": action,
        "last_price": closes[-1],
        "sma_9": round(fast, 6),
        "sma_21": round(slow, 6),
        "rsi_14": round(current_rsi, 2),
        "explanation": explanation,
        "candle_count": len(closes),
        "disclaimer": "Educational signal only; not a guarantee or financial advice.",
    }
