from __future__ import annotations

from typing import Any


def _sma(values: list[float], length: int) -> float:
    return sum(values[-length:]) / length


def _rsi(values: list[float], length: int = 14) -> float:
    changes = [values[i] - values[i - 1] for i in range(1, len(values))]
    recent = changes[-length:]
    gains = sum(change for change in recent if change > 0) / length
    losses = sum(-change for change in recent if change < 0) / length
    if losses == 0:
        return 100.0 if gains > 0 else 50.0
    return 100 - (100 / (1 + gains / losses))


def calculate_signal(candles: list[dict[str, Any]]) -> dict[str, Any]:
    closes = [float(c["close"]) for c in candles if c.get("close") is not None]
    if len(closes) < 30:
        raise ValueError("Kamida 30 ta sham ma'lumoti kerak.")
    fast, slow = _sma(closes, 9), _sma(closes, 21)
    current_rsi = _rsi(closes)
    if fast > slow and 45 <= current_rsi <= 68:
        action = "BUY"
        explanation = "Qisqa SMA uzun SMA dan yuqori, RSI esa haddan tashqari qizib ketmagan."
    elif fast < slow and 32 <= current_rsi <= 55:
        action = "SELL"
        explanation = "Qisqa SMA uzun SMA dan past, RSI esa haddan tashqari sotilgan hududda emas."
    else:
        action = "HOLD"
        explanation = "Indikatorlar aniq kirish shartini ko'rsatmayapti."
    return {
        "action": action,
        "last_price": closes[-1],
        "sma_9": round(fast, 6),
        "sma_21": round(slow, 6),
        "rsi_14": round(current_rsi, 2),
        "explanation": explanation,
        "candle_count": len(closes),
        "disclaimer": "O'quv signali; kafolat yoki moliyaviy maslahat emas.",
    }


def calculate_market_analysis(candles: list[dict[str, Any]]) -> dict[str, Any]:
    closes = [float(c["close"]) for c in candles if c.get("close") is not None]
    highs = [float(c["high"]) for c in candles if c.get("high") is not None]
    lows = [float(c["low"]) for c in candles if c.get("low") is not None]
    if len(closes) < 60 or len(highs) < 20 or len(lows) < 20:
        raise ValueError("Trend tahlili uchun kamida 60 ta sham ma'lumoti kerak.")

    last = closes[-1]
    sma20, sma50 = _sma(closes, 20), _sma(closes, 50)
    rsi = _rsi(closes)
    momentum = ((last / closes[-6]) - 1) * 100 if closes[-6] else 0.0
    score = 0
    score += 1 if last > sma20 else -1
    score += 1 if sma20 > sma50 else -1
    score += 1 if momentum > 0 else -1
    score += 1 if 50 < rsi < 70 else (-1 if 30 < rsi < 50 else 0)

    if score >= 3:
        trend = "UPTREND"
        outlook = "O'sish yo'nalishi kuchliroq"
    elif score <= -3:
        trend = "DOWNTREND"
        outlook = "Pasayish yo'nalishi kuchliroq"
    else:
        trend = "SIDEWAYS"
        outlook = "Noaniq yoki yonlama harakat"

    bullish_probability = max(20, min(80, 50 + score * 7))
    bearish_probability = 100 - bullish_probability
    recent_high = max(highs[-20:])
    recent_low = min(lows[-20:])
    if rsi >= 70:
        momentum_state = "RSI yuqori: narx qisqa muddatda ortiqcha qizigan bo'lishi mumkin."
    elif rsi <= 30:
        momentum_state = "RSI past: sotuv bosimi kuchli, qaytish ham yuz berishi mumkin."
    else:
        momentum_state = "RSI neytral diapazonda."

    return {
        "trend": trend,
        "outlook": outlook,
        "bullish_probability_estimate": bullish_probability,
        "bearish_probability_estimate": bearish_probability,
        "probability_note": "Bu tarixiy indikatorlardan tuzilgan taxminiy ball, statistik jihatdan tasdiqlangan prognoz yoki kafolat emas.",
        "last_price": round(last, 8),
        "sma_20": round(sma20, 8),
        "sma_50": round(sma50, 8),
        "rsi_14": round(rsi, 2),
        "momentum_5_candles_percent": round(momentum, 3),
        "resistance_20_candles": round(recent_high, 8),
        "support_20_candles": round(recent_low, 8),
        "momentum_note": momentum_state,
        "candle_count": len(closes),
        "disclaimer": "Bozor qachon o'sishini aniq aytib bo'lmaydi. Bu faqat texnik tahlil.",
    }
