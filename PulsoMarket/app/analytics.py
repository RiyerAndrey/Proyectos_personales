from __future__ import annotations

from typing import Any

def _ema(values: list[float], period: int) -> list[float | None]:
    if not values:
        return []
    alpha = 2 / (period + 1)
    result: list[float | None] = [None] * len(values)
    current = values[0]
    for index, value in enumerate(values):
        current = value * alpha + current * (1 - alpha) if index else value
        if index >= period - 1:
            result[index] = current
    return result

def _sma(values: list[float], period: int) -> list[float | None]:
    result: list[float | None] = [None] * len(values)
    for i in range(period - 1, len(values)):
        result[i] = sum(values[i - period + 1:i + 1]) / period
    return result

def _rsi(values: list[float], period: int = 14) -> list[float | None]:
    result: list[float | None] = [None] * len(values)
    if len(values) <= period:
        return result
    gains, losses = [], []
    for i in range(1, len(values)):
        delta = values[i] - values[i - 1]
        gains.append(max(delta, 0.0))
        losses.append(max(-delta, 0.0))
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    result[period] = 100.0 if avg_loss == 0 and avg_gain > 0 else (50.0 if avg_loss == 0 else 100 - 100 / (1 + avg_gain / avg_loss))
    for i in range(period + 1, len(values)):
        avg_gain = (avg_gain * (period - 1) + gains[i - 1]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i - 1]) / period
        result[i] = 100.0 if avg_loss == 0 and avg_gain > 0 else (50.0 if avg_loss == 0 else 100 - 100 / (1 + avg_gain / avg_loss))
    return result

def calculate_indicators(bars: list[dict[str, Any]]) -> dict[str, Any]:
    closes = [float(bar["close"]) for bar in bars]
    sma20, sma50, rsi14 = _sma(closes, 20), _sma(closes, 50), _rsi(closes, 14)
    ema12, ema26 = _ema(closes, 12), _ema(closes, 26)
    macd = [None if a is None or b is None else a - b for a, b in zip(ema12, ema26)]
    macd_values = [value for value in macd if value is not None]
    signal_tail = _ema(macd_values, 9) if macd_values else []
    signal = [None] * (len(macd) - len(signal_tail)) + signal_tail
    enriched = []
    for i, bar in enumerate(bars):
        enriched.append({**bar, "sma20": round(sma20[i], 4) if sma20[i] is not None else None,
                         "sma50": round(sma50[i], 4) if sma50[i] is not None else None,
                         "rsi14": round(rsi14[i], 2) if rsi14[i] is not None else None,
                         "macd": round(macd[i], 4) if macd[i] is not None else None,
                         "macd_signal": round(signal[i], 4) if signal[i] is not None else None})
    latest = enriched[-1] if enriched else {}
    return {"bars": enriched, "summary": {"sma20": latest.get("sma20"), "sma50": latest.get("sma50"),
            "rsi14": latest.get("rsi14"), "macd": latest.get("macd"), "macd_signal": latest.get("macd_signal")}}
