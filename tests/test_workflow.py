from __future__ import annotations

from fastapi.testclient import TestClient


def test_workflow(client: TestClient, auth_headers: dict[str, str]) -> None:
    payload = {
        "customer_email": "customer@example.com",
        "subject": "Payment failed after card update",
        "body": "The customer updated the card on file but checkout still returns a payment "
        "error.",
    }
    create_response = client.post(
        "/tickets",
        json=payload,
        headers=auth_headers,
    )
    assert create_response.status_code == 201
    assert create_response.json()["created_by_user_id"]

    record_id = create_response.json()["id"]
    analysis_response = client.post(
        f"/tickets/{record_id}/triage",
        headers=auth_headers,
    )
    assert analysis_response.status_code == 200
    assert analysis_response.json()["category"] == "billing"

    get_response = client.get(
        f"/tickets/{record_id}/triage",
        headers=auth_headers,
    )
    assert get_response.status_code == 200
