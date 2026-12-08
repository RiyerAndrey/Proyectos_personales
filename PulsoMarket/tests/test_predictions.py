from app.market_data import _demo_history
from app.predictions import run_experiment

def test_prediction_experiment_returns_validation_and_horizon():
    result = run_experiment(_demo_history("AAPL", 150), horizon=5)
    assert result["horizon"] == 5
    assert len(result["forecast"]) == 5
    assert result["validation"]["observations"] > 5
    assert "No es una recomendación" in result["warning"]
