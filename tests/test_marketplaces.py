import json
from unittest.mock import patch

import pytest

from ultron.marketplaces import read_ebay_snapshot, read_etsy_snapshot


class Response:
    def __init__(self, payload, status=200):
        self.status = status
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        return self.payload if size < 0 else self.payload[:size]


def test_etsy_snapshot_uses_live_read_only_endpoints_and_sanitises_receipts(monkeypatch):
    monkeypatch.setenv("ETSY_API_KEY", "test-key")
    monkeypatch.setenv("ETSY_ACCESS_TOKEN", "test-access")
    monkeypatch.setenv("ETSY_SHOP_ID", "69137371")
    responses = [
        {"user_id": 123},
        {"shop_id": 69137371, "shop_name": "Recovery369", "currency_code": "GBP", "listing_active_count": 2},
        {"count": 2, "results": [{"listing_id": 1}, {"listing_id": 2}]},
        {"count": 1, "results": [{
            "receipt_id": 88, "is_paid": True, "is_shipped": False,
            "is_delivered": False, "grandtotal": {"amount": 1049, "divisor": 100, "currency_code": "GBP"},
            "name": "Buyer Name", "first_line": "Private Address"
        }]},
    ]
    requests = []

    def fake_open(request, timeout):
        requests.append(request)
        return Response(responses[len(requests) - 1])

    with patch("urllib.request.urlopen", side_effect=fake_open):
        result = read_etsy_snapshot()

    assert result["source"] == "etsy-live"
    assert result["account"]["shop_name"] == "Recovery369"
    assert result["active_listing_count"] == 2
    assert result["receipt_count"] == 1
    assert result["receipts"][0]["receipt_id"] == 88
    assert "name" not in result["receipts"][0]
    assert "first_line" not in result["receipts"][0]
    assert all(request.get_method() == "GET" for request in requests)
    assert all(request.data is None for request in requests)
    assert all(request.get_header("X-api-key") == "test-key" for request in requests)


def test_etsy_snapshot_fails_closed_when_credentials_are_missing(monkeypatch):
    for key in ("ETSY_API_KEY", "ETSY_ACCESS_TOKEN", "ETSY_SHOP_ID"):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(RuntimeError, match="Etsy credentials"):
        read_etsy_snapshot()


def test_ebay_snapshot_uses_live_read_only_endpoints_and_reports_partial_pages(monkeypatch):
    monkeypatch.setenv("EBAY_ACCESS_TOKEN", "test-ebay-token")
    responses = [
        {"username": "children369"},
        {"total": 105, "offers": [{"offerId": "offer-1", "status": "PUBLISHED"}]},
        {"total": 1, "orders": [{
            "orderId": "23-15249-21756", "orderFulfillmentStatus": "NOT_STARTED",
            "orderPaymentStatus": "PAID",
            "pricingSummary": {"total": {"value": "10.49", "currency": "USD"}},
        }]},
    ]
    requests = []

    def fake_open(request, timeout):
        requests.append(request)
        return Response(responses[len(requests) - 1])

    with patch("urllib.request.urlopen", side_effect=fake_open):
        result = read_ebay_snapshot()

    assert result["source"] == "ebay-live"
    assert result["account"]["username"] == "children369"
    assert result["published_offer_count"] == 105
    assert result["offers_partial"] is True
    assert result["orders"][0]["order_id"] == "23-15249-21756"
    assert result["orders"][0]["payment_status"] == "PAID"
    assert result["orders"][0]["fulfilment_status"] == "NOT_STARTED"
    assert all(request.get_method() == "GET" for request in requests)
    assert all(request.data is None for request in requests)
    assert all(request.get_header("Authorization") == "Bearer test-ebay-token" for request in requests)
    assert all(request.get_header("X-ebay-c-marketplace-id") == "EBAY_GB" for request in requests)


def test_ebay_snapshot_fails_closed_when_access_token_is_missing(monkeypatch):
    monkeypatch.delenv("EBAY_ACCESS_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="eBay access token"):
        read_ebay_snapshot()


def test_marketplace_http_errors_do_not_leak_credentials(monkeypatch):
    monkeypatch.setenv("ETSY_API_KEY", "sensitive-test-key")
    monkeypatch.setenv("ETSY_ACCESS_TOKEN", "sensitive-access-token")
    monkeypatch.setenv("ETSY_SHOP_ID", "69137371")

    from urllib.error import HTTPError

    error = HTTPError("https://openapi.etsy.com/v3/application/users/me", 401, "unauthorized", {}, None)
    with patch("urllib.request.urlopen", side_effect=error), pytest.raises(RuntimeError) as raised:
        read_etsy_snapshot()

    assert "sensitive-test-key" not in str(raised.value)
    assert "sensitive-access-token" not in str(raised.value)
