import pytest
from fastapi.testclient import TestClient

from src.api.main import create_app
from src.services.complaint_service import ComplaintService
from tests.fakes import FakeDB, FakeStore, fake_repositories


@pytest.fixture
def client():
    store = FakeStore.sample()
    db = FakeDB(store)
    service = ComplaintService(db, fake_repositories(store))

    app = create_app(db=db, service=service)

    with TestClient(app) as test_client:
        yield test_client