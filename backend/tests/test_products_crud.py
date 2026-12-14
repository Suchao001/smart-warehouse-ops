"""API tests for Ticket #07: Warehouse Product CRUD and Restock endpoints."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_crud.db"
    monkeypatch.setenv("WAREHOUSE_DB_PATH", str(db_file))
    with TestClient(app) as test_client:
        yield test_client


def test_list_suppliers_and_create_product(client: TestClient) -> None:
    suppliers = client.get("/suppliers")
    assert suppliers.status_code == 200
    assert len(suppliers.json()) == 2

    res = client.post(
        "/products",
        json={
            "sku": "sku-999",
            "name": "Safety Gloves (Pair)",
            "stock_qty": 20,
            "min_threshold": 5,
            "unit_price": 150.0,
            "supplier_id": 1,
        },
    )
    assert res.status_code == 201
    created = res.json()
    assert created["sku"] == "SKU-999"
    assert created["is_low_stock"] is False

    # Duplicate SKU must return 409
    dup = client.post(
        "/products",
        json={
            "sku": "SKU-999",
            "name": "Duplicate Item",
            "stock_qty": 1,
            "min_threshold": 1,
            "unit_price": 10.0,
            "supplier_id": 1,
        },
    )
    assert dup.status_code == 409


def test_update_and_restock_product(client: TestClient) -> None:
    # SKU-002 (id=2) starts at stock_qty=8, min_threshold=10
    patched = client.patch(
        "/products/2",
        json={"name": "Thermal Label Roll v2", "min_threshold": 12},
    )
    assert patched.status_code == 200
    assert patched.json()["name"] == "Thermal Label Roll v2"
    assert patched.json()["min_threshold"] == 12

    restocked = client.post("/products/2/restock", json={"qty": 10})
    assert restocked.status_code == 200
    assert restocked.json()["stock_qty"] == 18
    assert restocked.json()["is_low_stock"] is False


def test_delete_product_and_block_if_orders_exist(client: TestClient) -> None:
    # Create fresh product and delete it
    created = client.post(
        "/products",
        json={
            "sku": "TMP-001",
            "name": "Temporary SKU",
            "stock_qty": 5,
            "min_threshold": 2,
            "unit_price": 50.0,
            "supplier_id": 1,
        },
    ).json()

    del_ok = client.delete(f"/products/{created['id']}")
    assert del_ok.status_code == 204

    # Create order on product 1 -> deleting product 1 must return 409
    order = client.post(
        "/orders",
        json={"customer_name": "FK Guard Buyer", "product_id": 1, "qty": 1},
    )
    assert order.status_code == 201
    del_conflict = client.delete("/products/1")
    assert del_conflict.status_code == 409
