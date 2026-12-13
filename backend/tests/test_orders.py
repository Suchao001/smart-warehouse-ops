"""API tests for inventory listing and atomic order creation."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Provide a TestClient backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "test_warehouse.db"
    monkeypatch.setenv("WAREHOUSE_DB_PATH", str(db_file))
    with TestClient(app) as test_client:
        yield test_client


def test_list_products_seeded(client: TestClient) -> None:
    response = client.get("/products")
    assert response.status_code == 200
    items = response.json()
    assert len(items) == 5
    # SKU-002 starts with stock_qty=8 < min_threshold=10
    sku_002 = next(item for item in items if item["sku"] == "SKU-002")
    assert sku_002["is_low_stock"] is True


def test_create_order_success_and_deducts_stock(client: TestClient) -> None:
    # SKU-001 starts at stock_qty=15, min_threshold=10
    res = client.post(
        "/orders",
        json={"customer_name": "Acme Co.", "product_id": 1, "qty": 3},
    )
    assert res.status_code == 201
    order = res.json()
    assert order["status"] == "CONFIRMED"
    assert order["qty"] == 3
    assert order["low_stock_triggered"] is False

    fetched = client.get(f"/orders/{order['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["customer_name"] == "Acme Co."

    products = client.get("/products").json()
    sku_001 = next(item for item in products if item["id"] == 1)
    assert sku_001["stock_qty"] == 12


def test_create_order_triggers_low_stock_flag(client: TestClient) -> None:
    # SKU-001 starts at 15, min_threshold=10 -> ordering 6 leaves 9 (< 10)
    res = client.post(
        "/orders",
        json={"customer_name": "Beta Ltd.", "product_id": 1, "qty": 6},
    )
    assert res.status_code == 201
    assert res.json()["low_stock_triggered"] is True


def test_create_order_insufficient_stock_returns_409(client: TestClient) -> None:
    # CLR-901 (id=4) starts with stock_qty=3
    res = client.post(
        "/orders",
        json={"customer_name": "Gamma Inc.", "product_id": 4, "qty": 5},
    )
    assert res.status_code == 409
    assert res.json()["detail"] == "Insufficient stock"

    # Stock must remain untouched at 3
    products = client.get("/products").json()
    clr_901 = next(item for item in products if item["id"] == 4)
    assert clr_901["stock_qty"] == 3


def test_missing_product_and_missing_order_return_404(client: TestClient) -> None:
    order_res = client.post(
        "/orders",
        json={"customer_name": "Ghost Buyer", "product_id": 999, "qty": 1},
    )
    assert order_res.status_code == 404

    get_res = client.get("/orders/999")
    assert get_res.status_code == 404


def test_invalid_qty_returns_422(client: TestClient) -> None:
    res = client.post(
        "/orders",
        json={"customer_name": "Zero Buyer", "product_id": 1, "qty": 0},
    )
    assert res.status_code == 422
