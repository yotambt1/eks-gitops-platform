from fastapi.testclient import TestClient

from app.main import app

c = TestClient(app)


def test_list_and_get():
    assert len(c.get("/products").json()) == 3
    assert c.get("/products/p-100").json()["name"] == "Mechanical keyboard"
    assert c.get("/products/nope").status_code == 404


def test_reserve_reduces_stock_and_rejects_oversell():
    before = c.get("/products/p-300").json()["stock"]
    r = c.post("/products/p-300/reserve", json={"quantity": 2})
    assert r.json()["stock_left"] == before - 2
    assert c.post("/products/p-300/reserve", json={"quantity": 99}).status_code == 409


def test_metrics():
    c.get("/products")
    assert 'http_requests_total{method="GET",path="/products"' in c.get("/metrics").text
