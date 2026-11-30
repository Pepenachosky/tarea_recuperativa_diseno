import pytest

from main import ORDER_REFS
from orders import map_status

ORDER = {"id": "ORD123", "status": "processed", "status_detail": "accredited",
         "total_amount": "49990", "items": [{"title": "Zapatilla Runner"}]}

@pytest.mark.parametrize("status,esperado", [
    ("processed", "aprobado"), ("failed", "rechazado"), ("processing", "pendiente"),
    ("action_required", "pendiente"), ("created", "sin_pagar"), ("canceled", "canceled"),
    ("expired", "expired"), ("refunded", "refunded"), ("charged_back", "charged_back"),
    ("raro", "desconocido"),
])
def test_map_status(status, esperado):
    assert map_status(status) == esperado

def test_get_order_from_memory(client, fake_order):
    ORDER_REFS["ref1"] = "ORD123"
    fake_order.get_response = {"status": 200, "response": ORDER}
    r = client.get("/api/orders/ref1")
    assert r.status_code == 200
    assert r.json() == {"order_id": "ORD123", "status": "processed", "status_detail": "accredited",
                        "total_amount": "49990", "items": [{"title": "Zapatilla Runner"}], "resultado": "aprobado"}
    assert fake_order.get_calls == ["ORD123"]
    assert fake_order.search_calls == []

def test_get_order_falls_back_to_search(client, fake_order):
    fake_order.search_response = {"status": 200, "response": {"data": [{"id": "ORD999", "external_reference": "ref-perdida"}]}}
    fake_order.get_response = {"status": 200, "response": {**ORDER, "id": "ORD999", "status": "failed", "status_detail": "rejected_by_issuer"}}
    r = client.get("/api/orders/ref-perdida")
    assert r.status_code == 200
    assert r.json()["order_id"] == "ORD999"
    assert r.json()["resultado"] == "rechazado"
    assert fake_order.search_calls == [{"external_reference": "ref-perdida"}]
    assert ORDER_REFS["ref-perdida"] == "ORD999"

def test_get_order_search_accepts_results_key(client, fake_order):
    fake_order.search_response = {"status": 200, "response": {"results": [{"id": "ORD777", "external_reference": "ref-results"}]}}
    fake_order.get_response = {"status": 200, "response": {**ORDER, "id": "ORD777"}}
    r = client.get("/api/orders/ref-results")
    assert r.status_code == 200
    assert r.json()["order_id"] == "ORD777"

def test_get_order_unknown_ref_returns_404(client, fake_order):
    fake_order.search_response = {"status": 200, "response": {"data": []}}
    r = client.get("/api/orders/no-existe")
    assert r.status_code == 404

def test_get_order_mp_error_returns_502(client, fake_order):
    ORDER_REFS["ref1"] = "ORD123"
    fake_order.get_response = {"status": 500, "response": {"message": "internal_error"}}
    r = client.get("/api/orders/ref1")
    assert r.status_code == 502

def test_get_order_search_error_returns_502(client, fake_order):
    fake_order.search_response = {"status": 500, "response": {"message": "boom"}}
    r = client.get("/api/orders/ref-x")
    assert r.status_code == 502
    assert r.json()["detail"]["mp_status"] == 500

def test_get_order_get_exception_returns_502(client, fake_order):
    ORDER_REFS["ref1"] = "ORD123"
    fake_order.raise_on_get = RuntimeError("red caida")
    r = client.get("/api/orders/ref1")
    assert r.status_code == 502
    assert r.json()["detail"] == {"error": "red caida"}

def test_get_order_search_exception_returns_502(client, fake_order):
    fake_order.raise_on_search = RuntimeError("red caida")
    r = client.get("/api/orders/ref-x")
    assert r.status_code == 502
    assert r.json()["detail"] == {"error": "red caida"}

def test_get_order_search_ignores_non_matching_order(client, fake_order):
    fake_order.search_response = {"status": 200, "response": {"data": [{"id": "OTRA", "external_reference": "otra-ref"}]}}
    r = client.get("/api/orders/ref-x")
    assert r.status_code == 404
    assert fake_order.get_calls == []
    assert "ref-x" not in ORDER_REFS

def test_get_order_picks_matching_among_results(client, fake_order):
    fake_order.search_response = {"status": 200, "response": {"data": [
        {"id": "OTRA", "external_reference": "otra-ref"},
        {"id": "ORD5", "external_reference": "ref-5"}]}}
    fake_order.get_response = {"status": 200, "response": {**ORDER, "id": "ORD5"}}
    r = client.get("/api/orders/ref-5")
    assert r.status_code == 200
    assert fake_order.get_calls == ["ORD5"]

def test_get_order_mp_404_returns_404(client, fake_order):
    ORDER_REFS["ref1"] = "ORD123"
    fake_order.get_response = {"status": 404, "response": {"message": "not found"}}
    r = client.get("/api/orders/ref1")
    assert r.status_code == 404
