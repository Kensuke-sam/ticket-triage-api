from __future__ import annotations

from fastapi.testclient import TestClient


def test_healthz(client: TestClient) -> None:
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_protected_route_requires_bearer_token(client: TestClient) -> None:
    payload = {
        "customer_email": "customer@example.com",
        "subject": "Payment failed after card update",
        "body": "The customer updated the card on file but checkout still returns a payment "
        "error.",
    }
    response = client.post("/tickets", json=payload)
    assert response.status_code == 401
