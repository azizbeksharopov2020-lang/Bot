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

    # Indicative risk levels from recent average candle range; no order is placed.
    ranges = [float(c["high"]) - float(c["low"]) for c in candles[-14:] if c.get("high") is not None and c.get("low") is not None]
    avg_range = sum(ranges) / len(ranges) if ranges else last * 0.005
    risk_distance = max(avg_range * 1.5, last * 0.001)
    if trend == "UPTREND":
        entry_price, stop_loss = last, last - risk_distance
        take_profit_1, take_profit_2 = last + risk_distance, last + risk_distance * 2
        setup_strength = min(90, 50 + abs(score) * 10)
    elif trend == "DOWNTREND":
        entry_price, stop_loss = last, last + risk_distance
        take_profit_1, take_profit_2 = last - risk_distance, last - risk_distance * 2
        setup_strength = min(90, 50 + abs(score) * 10)
    else:
        entry_price = stop_loss = take_profit_1 = take_profit_2 = None
        setup_strength = max(30, 50 + abs(score) * 5)

    return {
        "trend": trend,
        "outlook": outlook,
        "bullish_probability_estimate": bullish_probability,
        "bearish_probability_estimate": bearish_probability,
        "probability_note": "Bu tarixiy indikatorlardan tuzilgan taxminiy ball, statistik jihatdan tasdiqlangan prognoz yoki kafolat emas.",
        "last_price": round(last, 8),
        "signal_strength_estimate_percent": setup_strength,
        "entry_price_estimate": round(entry_price, 8) if entry_price is not None else None,
        "stop_loss_estimate": round(stop_loss, 8) if stop_loss is not None else None,
        "take_profit_1_estimate": round(take_profit_1, 8) if take_profit_1 is not None else None,
        "take_profit_2_estimate": round(take_profit_2, 8) if take_profit_2 is not None else None,
        "risk_level_note": "Entry, SL va TP so'nggi 14 shamning o'rtacha diapazonidan hisoblangan taxminiy darajalar; buyurtma emas.",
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


def calculate_early_warning(candles: list[dict[str, Any]]) -> dict[str, Any]:
    """Heuristic early-warning setup detector; not a price prediction."""
    usable = [c for c in candles if c.get("close") is not None]
    if len(usable) < 30:
        raise ValueError("Erta ogohlantirish uchun kamida 30 ta 1 daqiqalik sham kerak.")

    closes = [float(c["close"]) for c in usable]
    highs = [float(c.get("high", c["close"])) for c in usable]
    lows = [float(c.get("low", c["close"])) for c in usable]
    volumes = [float(c.get("volume") or 0) for c in usable]
    last = closes[-1]
    prior_closes = closes[-6:-1]
    short_return = ((last / closes[-4]) - 1) * 100 if closes[-4] else 0.0
    baseline_volume = sum(volumes[-21:-1]) / 20
    volume_ratio = volumes[-1] / baseline_volume if baseline_volume > 0 else 0.0
    recent_range = max(highs[-20:-1]) - min(lows[-20:-1])
    range_position = ((last - min(lows[-20:-1])) / recent_range) if recent_range > 0 else 0.5
    rsi = _rsi(closes)
    fast = _sma(closes, 5)
    slow = _sma(closes, 20)

    up_score = 0
    down_score = 0
    reasons_up: list[str] = []
    reasons_down: list[str] = []

    if fast > slow and last > fast:
        up_score += 1
        reasons_up.append("qisqa trend yuqoriga")
    if fast < slow and last < fast:
        down_score += 1
        reasons_down.append("qisqa trend pastga")
    if short_return > 0.08:
        up_score += 1
        reasons_up.append("so'nggi daqiqalarda ijobiy momentum")
    elif short_return < -0.08:
        down_score += 1
        reasons_down.append("so'nggi daqiqalarda salbiy momentum")
    if volume_ratio >= 1.5:
        if last >= usable[-1].get("open", last):
            up_score += 1
            reasons_up.append("savdo hajmi odatdagidan yuqori va sham ijobiy")
        else:
            down_score += 1
            reasons_down.append("savdo hajmi odatdagidan yuqori va sham salbiy")
    if range_position >= 0.85:
        up_score += 1
        reasons_up.append("narx yaqin oraliq yuqorisiga yaqin")
    elif range_position <= 0.15:
        down_score += 1
        reasons_down.append("narx yaqin oraliq pastiga yaqin")
    if 50 <= rsi <= 68:
        up_score += 1
        reasons_up.append("RSI o'sish tomonini qo'llab-quvvatlaydi")
    elif 32 <= rsi <= 50:
        down_score += 1
        reasons_down.append("RSI pasayish tomonini qo'llab-quvvatlaydi")

    if up_score >= 3 and up_score > down_score:
        status = "WATCH_UP"
        direction = "O'SISH OLDI BELGILARI"
        score = up_score
        reasons = reasons_up
    elif down_score >= 3 and down_score > up_score:
        status = "WATCH_DOWN"
        direction = "PASAYISH OLDI BELGILARI"
        score = down_score
        reasons = reasons_down
    else:
        status = "NO_SETUP"
        direction = "ANIQ BELGI YO'Q"
        score = max(up_score, down_score)
        reasons = ["Kuchli va bir-biriga mos keladigan belgilar yetarli emas."]

    # Estimate a range from recent 1-minute volatility; this is a scenario range,
    # not a statistically validated price forecast.
    one_minute_returns = [
        abs((closes[i] / closes[i - 1] - 1) * 100)
        for i in range(max(1, len(closes) - 15), len(closes))
        if closes[i - 1] > 0
    ]
    avg_abs_return = sum(one_minute_returns) / len(one_minute_returns) if one_minute_returns else 0.0
    move_5m = avg_abs_return * (5 ** 0.5) * 0.8
    move_15m = avg_abs_return * (15 ** 0.5) * 0.8

    if status == "WATCH_UP":
        forecast_low = last
        forecast_high = last * (1 + move_15m / 100)
    elif status == "WATCH_DOWN":
        forecast_low = last * (1 - move_15m / 100)
        forecast_high = last
    else:
        forecast_low = last * (1 - move_15m / 100)
        forecast_high = last * (1 + move_15m / 100)

    confidence = min(80, 50 + score * 6) if status != "NO_SETUP" else 50
    return {
        "status": status,
        "direction": direction,
        "setup_strength": f"{score}/5",
        "last_price": round(last, 8),
        "estimated_change_5m_percent": round(move_5m, 4),
        "estimated_change_15m_percent": round(move_15m, 4),
        "estimated_price_low_15m": round(forecast_low, 8),
        "estimated_price_high_15m": round(forecast_high, 8),
        "confidence_estimate_percent": confidence,
        "forecast_method": "So'nggi 15 ta 1 daqiqalik shamning o'rtacha mutlaq narx o'zgarishidan olingan taxminiy diapazon.",
        "rsi_14": round(rsi, 2),
        "volume_ratio": round(volume_ratio, 2),
        "short_momentum_percent": round(short_return, 4),
        "reasons": reasons,
        "monitoring_timeframe": "1m",
        "watch_window": "5 va 15 daqiqalik taxminiy diapazon; vaqt yoki yo'nalish kafolatlanmaydi.",
        "warning": "Bu indikator va yaqin tarixiy tebranishlarga asoslangan taxmin. Statistik kafolat yoki moliyaviy maslahat emas; haqiqiy narx diapazondan tashqariga chiqishi mumkin.",
    }
