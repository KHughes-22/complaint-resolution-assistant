from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal

from src.data.repositories.account_repository import AccountRepository
from src.data.repositories.complaint_repository import ComplaintRepository
from src.data.repositories.customer_repository import CustomerRepository
from src.data.repositories.history_repository import HistoryRepository
from src.api.schemas import CloseComplaintRequest
from src.data.repositories.service_request_repository import (
    ServiceRequestRepository,
)
from src.domain.errors import (
    ApprovalRequired,
    ForbiddenRole,
    InvalidTransition,
    NotFound,
)
from src.domain.models import (
    CLOSABLE,
    ComplaintStatus,
    Role,
    needs_approval,
    transition_problem,
)
from src.schema.complaint import NewComplaint, ComplaintSummary
from src.schema.history import History


@dataclass
class Repositories:
    customers: object
    accounts: object
    complaints: object
    history: object
    requests: object


def make_repositories(conn):
    """The real repositories, sharing one session and transaction."""
    return Repositories(
        CustomerRepository(conn),
        AccountRepository(conn),
        ComplaintRepository(conn),
        HistoryRepository(conn),
        ServiceRequestRepository(conn),
    )


  

def audit_event_id_for(history_id: int) -> str: 
    """Week 3 has no audit table: every write adds one history row, that row is the 
    write's audit record, and audit_event_id names it (H00281 -> AUD-000281). 
    Sprint 3's audit log replaces this.""" 
    return f"AUD-{history_id:06d}" 


class ComplaintService:
    def __init__(self,db,repositories=make_repositories,today=date.today,):
        self.db = db
        self.repositories = repositories
        self.today = today

    def get_customer(self, customer_id):
        with self.db.transaction() as conn:
            customer = (
                self.repositories(conn)
                .customers.get_by_id(customer_id)
            )

        if customer is None:
            raise NotFound(f"Customer {customer_id} not found.")

        return {
            "customer_id": customer["customer_id"],
            "first_name": customer["first_name"],
            "last_name": customer["last_name"],
            "segment": customer["segment"],
        }

    def get_all_complaints(self):
        with self.db.transaction() as conn:
            repos = self.repositories(conn)
            complaints = repos.complaints.get_all_complaints()
        return complaints


    
    def get_accounts(self, customer_id):
        with self.db.transaction() as conn:
            repos = self.repositories(conn)

            customer = repos.customers.get_by_id(customer_id)

            if customer is None:
                raise NotFound(f"Customer {customer_id} not found.")

            
            accounts = repos.accounts.get_by_customer_id(customer_id)


        return {
            "customer_id": customer_id,
            "accounts": accounts,
        }

    def get_complaint(self, complaint_id):
        with self.db.transaction() as conn:
            repos = self.repositories(conn)
            result = self._complaint_with_children(repos, complaint_id)

        return result

    def _complaint_with_children(self, repos, complaint_id):
        """Read the complaint and its related records."""
        complaint = repos.complaints.get_by_id(complaint_id)

        if complaint is None:
            raise NotFound(f"Complaint {complaint_id} not found.")

        history = repos.history.get_for_complaint(complaint_id)
        requests = repos.requests.get_for_customer(
            complaint["customer_id"]
        )

        return {
            **complaint,
            "history": history,
            "linked_service_requests": requests,
        }

    def change_status(self,complaint_id,target_status,reason,role,actor_id=None,):
        target = ComplaintStatus(_v(target_status))
        role = Role(_v(role))

        with self.db.transaction() as conn:
            repos = self.repositories(conn)

            complaint = repos.complaints.get_by_id(complaint_id)

            if complaint is None:
                raise NotFound(f"Complaint {complaint_id} not found.")

            current = ComplaintStatus(complaint["status"])
            problem = transition_problem(current, target, role)

            if problem == "INVALID_TRANSITION":
                raise InvalidTransition(
                    f"{current.value} -> {target.value} is not allowed "
                    f"through update_complaint_status."
                )

            if problem == "FORBIDDEN_ROLE":
                raise ForbiddenRole(
                    f"Role {role.value} may not move a complaint "
                    f"from {current.value} to {target.value}."
                )

            changed_at = datetime.now(timezone.utc)

            rows_updated = repos.complaints.update_status(
                complaint_id,
                target.value,
            )

            if rows_updated != 1:
                raise RuntimeError(
                    "Expected to update exactly one complaint."
                )

            history_id = repos.history.add(
                History(
                    status_history_id=repos.history.next_id(),
                    complaint_id=complaint_id,
                    old_status=current.value,
                    new_status=target.value,
                    changed_by=actor_id or role.value,
                    comments=reason,
                    status_timestamp=changed_at,
                )
            )

            result = {
                "complaint_id": complaint_id,
                "previous_status": current.value,
                "status": target.value,
                "changed_by": actor_id,
                "changed_at": changed_at,
                "audit_event_id": audit_event_id_for(history_id),
            }

        return result

    def close(self,complaint_id,close_complaint: CloseComplaintRequest, compensation_usd=Decimal("0"),role="Supervisor",actor_id=None,
        reason: str = "",):
        role = Role(_v(role))

        if role != Role.SUPERVISOR:
            raise ForbiddenRole(
                f"Role {role.value} may not close a complaint."
            )

        with self.db.transaction() as conn:
            repos = self.repositories(conn)

            complaint = repos.complaints.get_by_id(complaint_id)

            if complaint is None:
                raise NotFound(f"Complaint {complaint_id} not found.")

            current = ComplaintStatus(complaint["status"])

            if current not in CLOSABLE:
                raise InvalidTransition(
                    f"Complaint in {current.value} cannot be closed."
                )

            if needs_approval(compensation_usd):
                raise ApprovalRequired(
                    "The compensation amount requires approval."
                )

            today = self.today()
            changed_at = datetime.now(timezone.utc)

            rows_updated = repos.complaints.update_status(
                complaint_id,
                ComplaintStatus.CLOSED.value,
            )

            if rows_updated != 1:
                raise RuntimeError(
                    "Expected to update exactly one complaint."
                )

            history_id = repos.history.add(
                History(
                    status_history_id=repos.history.next_id(),
                    complaint_id=complaint_id,
                    old_status=current.value,
                    new_status=ComplaintStatus.CLOSED.value,
                    changed_by=actor_id or role.value,
                    comments=reason,
                    status_timestamp=changed_at,
                )
            )

            result = {
                "complaint_id": complaint_id,
                "previous_status": current.value,
                "status": ComplaintStatus.CLOSED.value,
                "closed_by": actor_id,
                "approval_id": None,
                "audit_event_id": audit_event_id_for(history_id),
            }

        return result

    def add_complaint(self, complaint: NewComplaint):
        with self.db.transaction() as conn:
            repos = self.repositories(conn)
            result = repos.complaints.add(complaint)

        return result


def _v(value):
    """Enum member or plain string -> plain string."""
    return getattr(value, "value", value)