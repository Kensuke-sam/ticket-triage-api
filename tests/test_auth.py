from __future__ import annotations

from fastapi.testclient import TestClient


def test_register_and_login(client: TestClient) -> None:
    register_payload = {
        "email": "owner@example.com",
        "full_name": "Repo Owner",
        "password": "very-secure-password",
    }
    register_response = client.post("/auth/register", json=register_payload)
    assert register_response.status_code == 201
    assert register_response.json()["email"] == "owner@example.com"

    login_response = client.post(
        "/auth/token",
        json={
            "email": register_payload["email"],
            "password": register_payload["password"],
        },
    )
    assert login_response.status_code == 200
    assert login_response.json()["token_type"] == "bearer"
