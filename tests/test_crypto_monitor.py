from ultron.crypto_monitor import assess_signal


def test_signal_requires_three_agreeing_confirmations_and_sixty_percent():
    snapshot = {
        "symbol": "BTCUSDT",
        "price": 90000,
        "change_24h_pct": 2.4,
        "signals": ["ema_bullish", "rsi_momentum", "volume_confirmation"],
        "support": 88000,
        "resistance": 92000,
        "invalidation": 88000,
    }
    result = assess_signal(snapshot)
    assert result["lean"] == "Spike up"
    assert result["confidence_pct"] >= 60
    assert len(result["signals"]) >= 3


def test_signal_suppresses_weak_or_conflicting_evidence():
    snapshot = {
        "symbol": "ETHUSDT",
        "price": 3000,
        "change_24h_pct": 0.1,
        "signals": ["ema_bullish", "rsi_bearish"],
        "support": 2900,
        "resistance": 3100,
        "invalidation": 2900,
    }
    result = assess_signal(snapshot)
    assert result["lean"] == "No strong signal"
    assert result["confidence_pct"] < 60
