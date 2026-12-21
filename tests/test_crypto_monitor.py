from ultron.crypto_monitor import assess_signal


def test_volume_supports_but_does_not_create_direction():
    snapshot = {"symbol": "BTCUSDT", "signals": ["volume_confirmation"]}
    result = assess_signal(snapshot)
    assert result["lean"] == "No strong signal"
    assert result["directional_confirmations"] == 0
    assert result["probability_pct"] is None


def test_two_directional_confirmations_create_an_upward_bias():
    snapshot = {
        "symbol": "BTCUSDT",
        "signals": ["ema_bullish", "rsi_momentum", "volume_confirmation"],
    }
    result = assess_signal(snapshot)
    assert result["lean"] == "Upward bias"
    assert result["signal_strength_pct"] >= 60
    assert result["probability_pct"] is None
    assert "NOT CALIBRATED" in result["probability_status"]


def test_bearish_signals_are_not_miscounted_as_bullish():
    snapshot = {
        "symbol": "ETHUSDT",
        "signals": ["ema_bearish", "rsi_bearish", "price_momentum_bearish"],
    }
    result = assess_signal(snapshot)
    assert result["lean"] == "Downward bias"
    assert result["directional_confirmations"] == 3


def test_conflicting_evidence_suppresses_a_directional_bias():
    snapshot = {
        "symbol": "ETHUSDT",
        "signals": ["ema_bullish", "rsi_bearish"],
    }
    result = assess_signal(snapshot)
    assert result["lean"] == "No strong signal"
    assert result["probability_pct"] is None
