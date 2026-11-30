import pytest
from main import ORDER_REFS
from orders import PRODUCTS, build_order_body


def test_build_order_body_matches_orders_api():
    body = build_order_body(PRODUCTS["zapato-001"], "abc123", "comprador@testuser.com", "http://localhost:5173")
    assert body["type"] == "online"
    assert body["processing_mode"] == "manual"
    assert body["total_amount"] == "49990"
    assert body["external_reference"] == "abc123"
    assert body["payer"] == {"email": "comprador@testuser.com"}
    assert body["items"] == [{"external_code": "zapato-001", "title": "Zapatilla Runner",
                              "description": "Zapatilla de running, talla 42",
                              "quantity": 1, "unit_price": "49990"}]
    online = body["config"]["online"]
    for key in ("success_url", "failure_url", "pending_url"):
        assert online[key] == "http://localhost:5173/resultado?ref=abc123"
    assert online["auto_return"] == "all"


def test_create_order_returns_checkout_url(client, fake_order):
    fake_order.create_response = {"status": 201, "response": {"id": "ORD123", "checkout_url": "https://sandbox.mp/checkout?order_id=ORD123"}}
    r = client.post("/api/orders", json={"product_id": "zapato-001"})
    assert r.status_code == 201
    data = r.json()
    assert data["order_id"] == "ORD123"
    assert data["checkout_url"] == "https://sandbox.mp/checkout?order_id=ORD123"
    assert len(data["external_reference"]) == 32
    assert ORDER_REFS[data["external_reference"]] == "ORD123"
    sent = fake_order.create_calls[0]
    assert sent["external_reference"] == data["external_reference"]
    assert sent["payer"]["email"] == "comprador@testuser.com"


def test_create_order_unknown_product_returns_404(client, fake_order):
    r = client.post("/api/orders", json={"product_id": "no-existe"})
    assert r.status_code == 404
    assert fake_order.create_calls == []


def test_create_order_mp_error_returns_502(client, fake_order):
    fake_order.create_response = {"status": 401, "response": {"message": "invalid_credentials"}}
    r = client.post("/api/orders", json={"product_id": "zapato-001"})
    assert r.status_code == 502
    assert r.json()["detail"]["mp_status"] == 401
    assert r.json()["detail"]["mp_response"] == {"message": "invalid_credentials"}


def test_create_order_sdk_exception_returns_502(client, fake_order):
    fake_order.raise_on_create = ConnectionError("sin red")
    r = client.post("/api/orders", json={"product_id": "zapato-001"})
    assert r.status_code == 502
    assert "sin red" in r.json()["detail"]["error"]


@pytest.mark.parametrize("resp", [{"checkout_url": "https://mp/x"}, {"id": "ORD1"}, {}])
def test_create_order_incomplete_201_returns_502(client, fake_order, resp):
    fake_order.create_response = {"status": 201, "response": resp}
    r = client.post("/api/orders", json={"product_id": "zapato-001"})
    assert r.status_code == 502
    assert r.json()["detail"] == {"mp_status": 201, "mp_response": resp}
