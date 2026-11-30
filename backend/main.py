import os
import uuid

import mercadopago
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel

from orders import PRODUCTS, build_order_body, map_status

load_dotenv()

app = FastAPI()

# external_reference -> order_id de Mercado Pago (en memoria)
ORDER_REFS: dict[str, str] = {}


def call_mp(fn, *args, expected: int = 200, not_found: str | None = None) -> dict:
    """Llama al SDK y devuelve `response`; traduce errores a HTTP 502.

    Si `not_found` se indica, un 404 de MP se traduce a HTTP 404 con ese mensaje.
    """
    try:
        result = fn(*args)
    except Exception as exc:
        raise HTTPException(status_code=502, detail={"error": str(exc)}) from exc
    if not_found is not None and result["status"] == 404:
        raise HTTPException(status_code=404, detail=not_found)
    if result["status"] != expected:
        raise HTTPException(
            status_code=502,
            detail={"mp_status": result["status"], "mp_response": result["response"]},
        )
    return result["response"]


def get_sdk() -> mercadopago.SDK:
    return mercadopago.SDK(os.getenv("MP_ACCESS_TOKEN", ""))


class CreateOrderRequest(BaseModel):
    product_id: str


@app.post("/api/orders", status_code=201)
def create_order(payload: CreateOrderRequest, sdk: mercadopago.SDK = Depends(get_sdk)):
    product = PRODUCTS.get(payload.product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    external_reference = uuid.uuid4().hex
    body = build_order_body(
        product,
        external_reference,
        os.getenv("MP_PAYER_EMAIL", ""),
        os.getenv("FRONTEND_URL", "http://localhost:5173"),
    )

    order = call_mp(sdk.order().create, body, expected=201)
    if "id" not in order or "checkout_url" not in order:
        raise HTTPException(status_code=502, detail={"mp_status": 201, "mp_response": order})
    ORDER_REFS[external_reference] = order["id"]
    return {
        "order_id": order["id"],
        "external_reference": external_reference,
        "checkout_url": order["checkout_url"],
    }


@app.get("/api/orders/{external_reference}")
def get_order(external_reference: str, sdk: mercadopago.SDK = Depends(get_sdk)):
    order_id = ORDER_REFS.get(external_reference)
    if order_id is None:
        found = call_mp(sdk.order().search, {"external_reference": external_reference})
        matches = found.get("data") or found.get("results") or []
        match = next((m for m in matches if m.get("external_reference") == external_reference), None)
        order_id = match.get("id") if match else None
        if order_id is None:
            raise HTTPException(status_code=404, detail="Orden no encontrada")
        ORDER_REFS[external_reference] = order_id

    order = call_mp(sdk.order().get, order_id, not_found="Orden no encontrada")
    return {
        "order_id": order["id"],
        "status": order["status"],
        "status_detail": order.get("status_detail"),
        "total_amount": order.get("total_amount"),
        "items": order.get("items", []),
        "resultado": map_status(order["status"]),
    }
