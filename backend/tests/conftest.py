import pytest
from fastapi.testclient import TestClient

from main import ORDER_REFS, app, get_sdk


class FakeOrder:
    def __init__(self):
        self.create_response = {"status": 201, "response": {}}
        self.get_response = {"status": 200, "response": {}}
        self.search_response = {"status": 200, "response": {}}
        self.raise_on_create = None
        self.raise_on_get = None
        self.raise_on_search = None
        self.create_calls = []
        self.get_calls = []
        self.search_calls = []

    def create(self, body, request_options=None):
        self.create_calls.append(body)
        if self.raise_on_create is not None:
            raise self.raise_on_create
        return self.create_response

    def get(self, order_id, request_options=None):
        self.get_calls.append(order_id)
        if self.raise_on_get is not None:
            raise self.raise_on_get
        return self.get_response

    def search(self, filters=None, request_options=None):
        self.search_calls.append(filters)
        if self.raise_on_search is not None:
            raise self.raise_on_search
        return self.search_response


class FakeSDK:
    def __init__(self, order):
        self._order = order

    def order(self):
        return self._order


@pytest.fixture
def fake_order():
    return FakeOrder()


@pytest.fixture
def client(fake_order, monkeypatch):
    monkeypatch.setenv("MP_PAYER_EMAIL", "comprador@testuser.com")
    monkeypatch.setenv("FRONTEND_URL", "http://localhost:5173")
    app.dependency_overrides[get_sdk] = lambda: FakeSDK(fake_order)
    ORDER_REFS.clear()
    yield TestClient(app)
    ORDER_REFS.clear()
    app.dependency_overrides.clear()
