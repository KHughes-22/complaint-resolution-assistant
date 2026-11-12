"""Exercise 3.1.2: service rules with fake repositories (no database).""" 

from datetime import date, datetime, timezone
import pytest 
from src.domain.errors import ForbiddenRole, InvalidTransition, NotFound 
from src.services.complaint_service import ComplaintService 
from tests.fakes import FakeDB, FakeStore, fake_repositories 

  
TODAY = date(2026, 9, 1) 

@pytest.fixture 

def store(): 
    return FakeStore.sample() 

@pytest.fixture 

def service(store): 

    return ComplaintService(FakeDB(store), fake_repositories(store), today=lambda: TODAY) 


def test_change_status_writes_one_history_row(service, store): 

    result = service.change_status(
        "CMP001",
        "In Review",
        "Picked up",
        role="Analyst",
        actor_id="EMP001",
    )

    assert (result["previous_status"], result["status"]) == ("Open", "In Review") 

    assert store.history[-1] == {
        "status_history_id": 6,
        "complaint_id": "CMP001",
        "old_status": "Open",
        "new_status": "In Review",
        "changed_by": "EMP001",
        "comments": "Picked up",
        "status_timestamp": result["changed_at"],
    }

    assert result["audit_event_id"] == "AUD-000006"          # names that history row 

  

def test_analyst_cannot_move_escalated_back(service): 

    # worked example in the brief 

    with pytest.raises(ForbiddenRole): 

        service.change_status("CMP003", "In Review", "Back to review", role="Analyst") 


def test_get_complaint(service, store):
    result = service.get_complaint("CMP002")

    expected_history = []
    for row in store.history:
        if row["complaint_id"] == "CMP002":
            expected_history.append(row)

    assert result["history"] == expected_history
    assert result["complaint_id"] == "CMP002"
    assert (result["customer_id"], result["account_id"], result["category"]) == ("CUS002", "ACC002" ,"Fees")

def test_get_complaint_not_found(service):
    with pytest.raises(NotFound):
        service.get_complaint("CMP000")
    
def test_get_customer(service,store):
    result = service.get_customer("CUS002")
    assert result["customer_id"] == "CUS002"

def test_get_customer_raises_not_found(service):
    with pytest.raises(NotFound):
        service.get_customer("CUS00000")


def test_get_account(service):
    result = service.get_accounts("CUS002")
    assert result["customer_id"] == "CUS002"
    assert result["accounts"][0]["account_id"] == "ACC002"

def test_get_accounts_returns_empty_list(service,store):
    store.accounts.clear()

    result = service.get_accounts("CUS002")

    assert result == {
        "customer_id": "CUS002",
        "accounts": [],
    }