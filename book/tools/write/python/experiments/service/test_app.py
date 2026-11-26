import pytest
from fastapi.testclient import TestClient
from app import app, DB

@pytest.fixture
def client():
    DB.clear()
    return TestClient(app)

def test_create_and_get(client):
    r = client.post("/orders", json={"sku": "ABC-1234", "quantity": 3})
    assert r.status_code == 201
    assert client.get(f"/orders/{r.json()['id']}").json()["quantity"] == 3

@pytest.mark.parametrize("payload", [
    {"sku": "abc-1234", "quantity": 3},      # pattern
    {"sku": "ABC-1234", "quantity": 0},      # gt=0
    {"sku": "ABC-1234", "quantity": "many"}, # not an int
])
def test_rejects_bad_input(client, payload):
    assert client.post("/orders", json=payload).status_code == 422

def test_missing(client):
    assert client.get("/orders/99").status_code == 404
