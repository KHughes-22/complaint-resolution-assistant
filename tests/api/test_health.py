from fastapi.testclient import TestClient
from psycopg import OperationalError

from src.api.main import create_app


def test_live_without_database(client):
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_returns_503_when_database_unavailable():
    class UnavailableDB:
        def transaction(self):
            raise OperationalError("Database unavailable")

    app = create_app(
        db=UnavailableDB(),
        service=object(),
    )

    with TestClient(app) as client:
        response = client.get("/health/ready")

        assert response.status_code == 503
        assert response.json() == {
            "error": {
                "code": "DEPENDENCY_UNAVAILABLE",
                "message": "Complaint database unavailable.",
                "correlation_id": "",
                "retryable": True,
            }
        }

        live_response = client.get("/health/live")

        assert live_response.status_code == 200
        assert live_response.json() == {"status": "ok"}