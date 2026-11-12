"""In-memory fakes for unit and API tests (Exercise 3.1.2). No database needed.

    store = FakeStore.sample()
    service = ComplaintService(FakeDB(store), fake_repositories(store), today=lambda: date(2026, 9, 1))

FakeDB.transaction() copies the store first and puts the copy back if the block
raises, so the fakes roll back like the real database does.
"""
import copy
from contextlib import contextmanager
from datetime import date, datetime, timezone

from src.services.complaint_service import Repositories


class FakeStore:
    def __init__(self):
        self.customers, self.accounts, self.complaints = {}, {}, {}
        self.history, self.requests = [], []

    @classmethod
    def sample(cls):
        s = cls()
        s.customers["CUS002"] = {"customer_id": "CUS002", "first_name": "Emily", "last_name": "Moore",
                                "segment": "Retail"}
        s.accounts["ACC002"] = {"account_id": "ACC002", "customer_id": "CUS002", "account_type": "Savings",
                                "status": "Active"}
        for cid, status in [("CMP001", "Open"),("CMP002", "In Review"),("CMP003", "Escalated"),("CMP004", "Closed"),("CMP005", "Pending Approval"),]:
            s.complaints[cid] = {"complaint_id": cid,"customer_id": "CUS002","account_id": "ACC002",
            "category": "Fees","status": status,"date_opened": date(2026, 8, 1),
            "date_closed": (date(2026, 8, 20) if status == "Closed" else None),
            "channel": "Web","priority": "Medium",}
            s.history.append({"status_history_id": len(s.history) + 1,"complaint_id": cid,
            "old_status": None,"new_status": status,"changed_at": date(2026, 8, 1),
            "changed_by_role": "System",
        })
        return s


class FakeDB:
    def __init__(self, store):
        self.store = store

    @contextmanager
    def transaction(self):
        saved = copy.deepcopy(self.store.__dict__)
        try:
            yield None
        except Exception:
            self.store.__dict__.clear()
            self.store.__dict__.update(saved)
            raise


class FakeCustomers:
    def __init__(self, s): self.s = s
    def get_by_id(self, customer_id): return self.s.customers.get(customer_id)


class FakeAccounts:
    def __init__(self, s): self.s = s
    def get_by_customer_id(self, customer_id):
        return sorted((a for a in self.s.accounts.values() if a["customer_id"] == customer_id),
                      key=lambda a: a["account_id"])


class FakeComplaints:
    def __init__(self, s): self.s = s
    def get_by_id(self, complaint_id):
        row = self.s.complaints.get(complaint_id)
        return dict(row) if row else None
    def update_status(self, complaint_id, status, date_closed=None):
        self.s.complaints[complaint_id].update(status=status, date_closed=date_closed)
        return 1


class FakeHistory:
    def __init__(self, s): self.s = s
    def get_for_complaint(self, complaint_id):
        return [h for h in self.s.history if h["complaint_id"] == complaint_id]
    def add(self, history):
        self.s.history.append(history.model_dump())
        return history.status_history_id
    def next_id(self):
        return max(
            (h["status_history_id"] for h in self.s.history),
            default=0,
        ) + 1

class FakeRequests:
    def __init__(self, s): self.s = s
    def get_complaint(self, complaint_id):
        return [r for r in self.s.requests if r.get("complaint_id") == complaint_id]
    def get_for_customer(self, customer_id):
        requests = []

        for row in self.s.requests:
            if row.get("customer_id") == customer_id:
                requests.append(row)

        return requests

def fake_repositories(store):
    return lambda _conn: Repositories(FakeCustomers(store), FakeAccounts(store), FakeComplaints(store),
                                      FakeHistory(store), FakeRequests(store))
