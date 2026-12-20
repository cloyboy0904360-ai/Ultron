from ultron.coinbase_scanner import scan_market, scan_product


def test_scan_product_calculates_movement_and_labels_signal():
    rows = []
    for index in range(24):
        price = 100 + index * 0.2
        rows.append({
            "start": str(1_800_000_000 + index * 3600),
            "open": str(price), "close": str(price + 0.2),
            "high": str(price + 0.5), "low": str(price - 0.1),
            "volume": "10",
        })

    def fake_fetch(url):
        return {"candles": rows}

    result = scan_product(
        {"product_id": "BTC-USD", "base_currency_id": "BTC", "quote_currency_id": "USD"},
        fetch_json=fake_fetch,
        now=1_800_000_000 + 24 * 3600,
    )
    assert result["product_id"] == "BTC-USD"
    assert result["change_24h_pct"] > 3
    assert result["signal"] == "BULLISH_MOMENTUM"
    assert result["volume_24h_base_estimate"] == 240


def test_scan_market_is_read_only_and_reports_partial_failures():
    def fake_fetch(url):
        if "/market/products?" in url:
            return {"products": [
                {"product_id": "BTC-USD", "base_currency_id": "BTC",
                 "quote_currency_id": "USD", "status": "online"},
            ]}
        return {"candles": []}

    report = scan_market(max_products=1, fetch_json=fake_fetch)
    assert report["status"] == "FAILED"
    assert report["products_scanned"] == 0
    assert report["read_only"] is True
    assert report["trading_enabled"] is False
    assert report["errors"][0]["product_id"] == "BTC-USD"
