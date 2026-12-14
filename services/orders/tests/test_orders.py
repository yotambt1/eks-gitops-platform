import httpx
import pytest
from fastapi.testclient import TestClient

from app import main


def fake_catalog(handler):
    return lambda: httpx.Client(base_url="http://catalog", transport=httpx.MockTransport(handler))


@pytest.fixture
def client():
    return TestClient(main.app)


def test_order_placed(client, monkeypatch):
    monkeypatch.setattr(main, "catalog", fake_catalog(lambda req: httpx.Response(200, json={"stock_left": 3})))
    r = client.post("/orders", json={"product_id": "p-100", "quantity": 1})
    assert r.status_code == 201
    assert client.get(f"/orders/{r.json()['id']}").json()["product_id"] == "p-100"


def test_out_of_stock_passes_through(client, monkeypatch):
    monkeypatch.setattr(
        main, "catalog", fake_catalog(lambda req: httpx.Response(409, json={"detail": "not enough stock"}))
    )
    assert client.post("/orders", json={"product_id": "p-100", "quantity": 5}).status_code == 409


def test_catalog_down_returns_502(client, monkeypatch):
    def boom(req):
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(main, "catalog", fake_catalog(boom))
    assert client.post("/orders", json={"product_id": "p-100", "quantity": 1}).status_code == 502
    assert client.get("/readyz").status_code == 503
