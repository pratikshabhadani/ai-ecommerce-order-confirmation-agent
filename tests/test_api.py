import importlib
import sqlite3

from fastapi.testclient import TestClient
import app.main as api


def setup_client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_orders.db"
    monkeypatch.setattr(api, "DB_PATH", db_path)
    monkeypatch.setattr(api, "API_TOKEN", "test-secret")
    api.init_db()
    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            INSERT INTO orders(order_id, customer_name, phone_number, product_name, price_paise, currency, status)
            VALUES ('ORDTEST1', 'Test Customer', '+919876543210', 'Test Product', 12500, 'INR', 'pending')
        """)
    return TestClient(api.app)


def headers():
    return {"Authorization": "Bearer test-secret"}


def test_lookup_found(tmp_path, monkeypatch):
    client = setup_client(tmp_path, monkeypatch)
    response = client.post("/api/orders/lookup", headers=headers(),
                           json={"phone_number": "+919876543210"})
    assert response.status_code == 200
    assert response.json()["found"] is True
    assert response.json()["order_id"] == "ORDTEST1"
    assert response.json()["price"] == "INR 125.00"


def test_wrong_phone_cannot_confirm(tmp_path, monkeypatch):
    client = setup_client(tmp_path, monkeypatch)
    response = client.post("/api/orders/confirm", headers=headers(),
                           json={"order_id": "ORDTEST1", "phone_number": "+919876543211"})
    assert response.status_code == 200
    assert response.json()["success"] is False
    assert response.json()["result"] == "not_found"


def test_confirm_pending_order(tmp_path, monkeypatch):
    client = setup_client(tmp_path, monkeypatch)
    response = client.post("/api/orders/confirm", headers=headers(),
                           json={"order_id": "ORDTEST1", "phone_number": "+919876543210"})
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["status"] == "confirmed"


def test_repeated_confirm_is_idempotent(tmp_path, monkeypatch):
    client = setup_client(tmp_path, monkeypatch)
    payload = {"order_id": "ORDTEST1", "phone_number": "+919876543210"}
    first = client.post("/api/orders/confirm", headers=headers(), json=payload)
    second = client.post("/api/orders/confirm", headers=headers(), json=payload)
    assert first.json()["result"] == "updated"
    assert second.json()["result"] == "already_in_requested_state"


def test_cannot_cancel_after_confirm(tmp_path, monkeypatch):
    client = setup_client(tmp_path, monkeypatch)
    payload = {"order_id": "ORDTEST1", "phone_number": "+919876543210"}
    client.post("/api/orders/confirm", headers=headers(), json=payload)
    response = client.post("/api/orders/cancel", headers=headers(), json=payload)
    assert response.json()["success"] is False
    assert response.json()["result"] == "conflict"
    assert response.json()["status"] == "confirmed"


def test_missing_auth_rejected(tmp_path, monkeypatch):
    client = setup_client(tmp_path, monkeypatch)
    response = client.post("/api/orders/lookup", json={"phone_number": "+919876543210"})
    assert response.status_code == 401
