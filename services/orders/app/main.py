"""Orders service: places orders and reserves stock in the catalog service."""

import os
import time
import uuid

import httpx
from fastapi import FastAPI, HTTPException
from prometheus_client import Counter
from pydantic import BaseModel, Field

from .metrics import instrument

VERSION = os.getenv("APP_VERSION", "dev")
CATALOG_URL = os.getenv("CATALOG_URL", "http://localhost:8001")
TIMEOUT = float(os.getenv("CATALOG_TIMEOUT_SECONDS", "2"))

app = FastAPI(title="orders", version=VERSION)
instrument(app)
ORDERS_PLACED = Counter("orders_placed_total", "Orders placed")
CATALOG_ERRORS = Counter("catalog_call_errors_total", "Failed calls to the catalog service", ["reason"])

ORDERS: dict[str, dict] = {}


class OrderIn(BaseModel):
    product_id: str
    quantity: int = Field(gt=0, le=100)


def catalog() -> httpx.Client:
    return httpx.Client(base_url=CATALOG_URL, timeout=TIMEOUT)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    # ready only if the dependency answers: keeps traffic off pods that can't serve
    try:
        with catalog() as c:
            c.get("/healthz").raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(503, "catalog unreachable") from exc
    return {"status": "ready", "version": VERSION}


@app.post("/orders", status_code=201)
def place_order(o: OrderIn):
    try:
        with catalog() as c:
            r = c.post(f"/products/{o.product_id}/reserve", json={"quantity": o.quantity})
    except httpx.TimeoutException as exc:
        CATALOG_ERRORS.labels("timeout").inc()
        raise HTTPException(504, "catalog timed out") from exc
    except httpx.HTTPError as exc:
        CATALOG_ERRORS.labels("connection").inc()
        raise HTTPException(502, "catalog unavailable") from exc

    if r.status_code in (404, 409):
        raise HTTPException(r.status_code, r.json().get("detail"))
    if r.status_code >= 400:
        CATALOG_ERRORS.labels(f"http_{r.status_code}").inc()
        raise HTTPException(502, "catalog error")

    order = {
        "id": uuid.uuid4().hex[:10],
        "product_id": o.product_id,
        "quantity": o.quantity,
        "created_at": time.time(),
    }
    ORDERS[order["id"]] = order
    ORDERS_PLACED.inc()
    return order


@app.get("/orders/{order_id}")
def get_order(order_id: str):
    if order_id not in ORDERS:
        raise HTTPException(404, "order not found")
    return ORDERS[order_id]
