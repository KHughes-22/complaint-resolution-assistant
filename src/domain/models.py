from enum import Enum
from decimal import Decimal


class ComplaintStatus(str, Enum): 
    OPEN = "OPEN" 
    UNDER_REVIEW = "UNDER_REVIEW" 
    IN_PROGRESS = "IN_PROGRESS"
    ESCALATED = "ESCALATED" 
    RESOVOLED = "RESOLVED"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    CLOSED = 'CLOSED'

class Category(str, Enum):
    FEE_DISPUTE = "Fee Dispute"
    SERVICE_DELAY = "Service Delay"
    TRANSACTION_ERROR = "Transaction Error"
    ONLINE_BANKING = "Online Banking"
    CARD_ISSUE = "Card Issue"
    FRAUD_CLAIM = "Fraud Claim"
    CUSTOMER_SERVICE = "Customer Service"

class Priority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"

class Channel(str, Enum):
    EMAIL = "Email"
    PHONE = "Phone"
    CHAT = "Chat"
    IN_PERSON = "In Person"

class Role(str, Enum):
    CUSTOMER = "Customer"
    ANALYST = "Analyst"
    MANAGER = "Manager"
    SUPERVISOR = "Supervisor"

class AccessLabel(str, Enum):
    INTERNAL = "Internal"
    RESTRICTED = "Restricted"


#our current document restrictions to the employee.
#currently only analyst and manager can see internal documents.
ROLE_ACCESS_LABELS: dict[Role, frozenset[AccessLabel]] = {
    Role.ANALYST: frozenset({
        AccessLabel.INTERNAL,
    }),
    Role.MANAGER: frozenset({
        AccessLabel.INTERNAL,
        AccessLabel.RESTRICTED
    }),
    Role.SUPERVISOR: frozenset({
        AccessLabel.INTERNAL,
        AccessLabel.RESTRICTED,
    })
}

ALLOWED_TRANSITIONS = {
    (ComplaintStatus.OPEN, ComplaintStatus.IN_PROGRESS): {Role.ANALYST},
    (ComplaintStatus.IN_PROGRESS, ComplaintStatus.UNDER_REVIEW): {Role.ANALYST},
    (ComplaintStatus.IN_PROGRESS, ComplaintStatus.UNDER_REVIEW): {Role.SUPERVISOR},
    (ComplaintStatus.ESCALATED, ComplaintStatus.UNDER_REVIEW): {Role.MANAGER},
    (ComplaintStatus.OPEN, ComplaintStatus.IN_PROGRESS): {Role.SUPERVISOR},
    (ComplaintStatus.OPEN, ComplaintStatus.IN_PROGRESS): {Role.SUPERVISOR},
    (ComplaintStatus.OPEN, ComplaintStatus.UNDER_REVIEW): {Role.SUPERVISOR},
    (ComplaintStatus.UNDER_REVIEW, ComplaintStatus.ESCALATED): {Role.SUPERVISOR},
    (ComplaintStatus.CLOSED, ComplaintStatus.OPEN): {Role.SUPERVISOR}
}

CLOSABLE = {
    ComplaintStatus.UNDER_REVIEW,
    ComplaintStatus.OPEN,
}

APPROVAL_THRESHOLD_CAD = Decimal("1000")

def can_transition(current, target, role): 

    """True if `role` may move a complaint from `current` to `target` via PATCH.""" 
    return role in ALLOWED_TRANSITIONS.get((current, target), set())

  

def transition_problem(current, target, role): 

    """None if allowed, else the contract error code that explains why not: 

    INVALID_TRANSITION (no such transition) or FORBIDDEN_ROLE (wrong role).""" 
    if (current, target) not in ALLOWED_TRANSITIONS:
        return "INVALID_TRANSITION"
    if role not in ALLOWED_TRANSITIONS[(current, target)]:
        return "FORBIDDEN_ROLE"
    return None

def needs_approval(compensation_usd): 

    """True when the amount is above CAD 1,000.00 (strictly above).""" 
    return Decimal(compensation_usd) > APPROVAL_THRESHOLD_CAD