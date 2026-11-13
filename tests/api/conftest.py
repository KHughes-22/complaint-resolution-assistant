import pytest
from fastapi.testclient import TestClient

from src.api.main import create_app
from src.services.complaint_service import ComplaintService
from tests.fakes import FakeDB, FakeStore, fake_repositories

ANALYST = {
    "X-Actor-Id": "EMP001",
    "X-Actor-Role": "Analyst",
    "X-Actor-Type": "human",
}

SUPERVISOR = {
    "X-Actor-Id": "EMP002",
    "X-Actor-Role": "Supervisor",
    "X-Actor-Type": "human",
}

@pytest.fixture
def client():
    store = FakeStore.sample()
    db = FakeDB(store)
    service = ComplaintService(db, fake_repositories(store))

    app = create_app(db=db, service=service)

    with TestClient(app) as test_client:
        yield test_client