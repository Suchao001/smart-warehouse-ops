"""API tests for SOP document listing and citation viewing endpoints."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_sops.db"
    monkeypatch.setenv("WAREHOUSE_DB_PATH", str(db_file))
    with TestClient(app) as test_client:
        yield test_client


def test_list_sops_returns_all_mock_docs(client: TestClient) -> None:
    res = client.get("/sops")
    assert res.status_code == 200
    docs = res.json()
    assert len(docs) == 3
    filenames = {d["filename"] for d in docs}
    assert filenames == {
        "warehouse_receiving_sop.md",
        "order_fulfillment_and_returns.md",
        "low_stock_reorder_policy.md",
    }


def test_get_single_sop_by_filename(client: TestClient) -> None:
    res = client.get("/sops/order_fulfillment_and_returns.md")
    assert res.status_code == 200
    body = res.json()
    assert body["filename"] == "order_fulfillment_and_returns.md"
    assert "SOP-02" in body["title"]
    assert "CLR-" in body["content"]


def test_get_sop_blocks_missing_and_traversal(client: TestClient) -> None:
    assert client.get("/sops/nonexistent.md").status_code == 404
    assert client.get("/sops/..%2FREADME.md").status_code == 404
