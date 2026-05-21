from fastapi.testclient import TestClient

from app.main import app


def test_healthz_returns_ok() -> None:
    with TestClient(app) as client:
        response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers.get("x-request-id")


def test_readyz_returns_ready() -> None:
    with TestClient(app) as client:
        response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_request_id_echoed_when_provided() -> None:
    with TestClient(app) as client:
        response = client.get("/healthz", headers={"x-request-id": "abc-123"})
    assert response.headers.get("x-request-id") == "abc-123"
