"""Tests for Micro 3.1: Non-blocking low-stock webhook delivery."""

from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_warehouse.db"
    monkeypatch.setenv("WAREHOUSE_DB_PATH", str(db_file))
    monkeypatch.setenv("N8N_LOW_STOCK_WEBHOOK_URL", "http://localhost:5678/webhook/low-stock")
    with TestClient(app) as test_client:
        yield test_client


def test_post_order_emits_low_stock_webhook(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: list[dict] = []

    class DummyResponse:
        def raise_for_status(self) -> None:
            return None

    def fake_post(url: str, json: dict, timeout: float):
        captured.append({"url": url, "json": json, "timeout": timeout})
        return DummyResponse()

    monkeypatch.setattr("app.webhook.httpx.post", fake_post)

    # SKU-001 starts at 15, min_threshold=10 -> ordering 6 drops it to 9
    res = client.post(
        "/orders",
        json={"customer_name": "Webhook Test Co.", "product_id": 1, "qty": 6},
    )
    assert res.status_code == 201
    assert res.json()["low_stock_triggered"] is True
    assert len(captured) == 1
    assert captured[0]["url"] == "http://localhost:5678/webhook/low-stock"
    assert captured[0]["json"]["event"] == "low_stock_alert"
    assert captured[0]["json"]["sku"] == "SKU-001"
    assert captured[0]["json"]["current_qty"] == 9
    assert captured[0]["json"]["lead_time_days"] == 7


def test_post_order_succeeds_even_when_webhook_fails(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failing_post(*args, **kwargs):
        raise httpx.ConnectError("n8n is down")

    monkeypatch.setattr("app.webhook.httpx.post", failing_post)

    res = client.post(
        "/orders",
        json={"customer_name": "Resilient Buyer", "product_id": 1, "qty": 6},
    )
    assert res.status_code == 201
    assert res.json()["status"] == "CONFIRMED"
    assert res.json()["low_stock_triggered"] is True
