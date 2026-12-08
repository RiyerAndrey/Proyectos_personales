from app.analytics import calculate_indicators

def sample_bars(count=80):
    return [{"date": f"2026-01-{(i % 28) + 1:02d}", "open": 100 + i, "high": 102 + i,
             "low": 99 + i, "close": 100 + i, "volume": 1000 + i} for i in range(count)]

def test_calculate_indicators_returns_expected_lengths():
    bars = sample_bars()
    result = calculate_indicators(bars)
    assert len(result["bars"]) == len(bars)
    assert result["summary"]["sma20"] == 169.5
    assert result["summary"]["sma50"] == 154.5
    assert result["summary"]["rsi14"] == 100.0

def test_indicators_are_none_until_enough_history_exists():
    result = calculate_indicators(sample_bars(10))
    assert result["summary"]["sma20"] is None
    assert result["summary"]["sma50"] is None
    assert result["summary"]["rsi14"] is None
