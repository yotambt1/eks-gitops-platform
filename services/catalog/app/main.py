"""Catalog service: products and stock."""

import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .metrics import instrument

VERSION = os.getenv("APP_VERSION", "dev")
app = FastAPI(title="catalog", version=VERSION)
instrument(app)


class Product(BaseModel):
    id: str
    name: str
    price: float = Field(gt=0)
    stock: int = Field(ge=0)


PRODUCTS: dict[str, Product] = {
    p.id: p
    for p in [
        Product(id="p-100", name="Mechanical keyboard", price=89.0, stock=25),
        Product(id="p-200", name="USB-C dock", price=129.0, stock=10),
        Product(id="p-300", name="27\" monitor", price=249.0, stock=5),
    ]
}


class Reservation(BaseModel):
    quantity: int = Field(gt=0, le=100)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    return {"status": "ready", "version": VERSION}


@app.get("/products")
def list_products():
    return list(PRODUCTS.values())


@app.get("/products/{product_id}")
def get_product(product_id: str):
    if product_id not in PRODUCTS:
        raise HTTPException(404, "product not found")
    return PRODUCTS[product_id]


@app.post("/products/{product_id}/reserve")
def reserve(product_id: str, r: Reservation):
    product = get_product(product_id)
    if product.stock < r.quantity:
        raise HTTPException(409, "not enough stock")
    product.stock -= r.quantity
    return {"product_id": product_id, "reserved": r.quantity, "stock_left": product.stock}
