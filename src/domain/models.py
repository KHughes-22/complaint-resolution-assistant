from enum import Enum
from decimal import Decimal


class ComplaintStatus(str, Enum): 
    OPEN = "Open" 
    IN_REVIEW = "In Review" 
    PENDING_APPROVAL = "Pending Approval" 
    ESCALATED = "Escalated" 
    CLOSED = 'Closed'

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


ALLOWED_TRANSITIONS = {
    (ComplaintStatus.OPEN, ComplaintStatus.IN_REVIEW): {Role.ANALYST},
    (ComplaintStatus.IN_REVIEW, ComplaintStatus.PENDING_APPROVAL): {Role.ANALYST},
    (ComplaintStatus.PENDING_APPROVAL, ComplaintStatus.ESCALATED): {Role.MANAGER},
    (ComplaintStatus.ESCALATED, ComplaintStatus.CLOSED): {Role.MANAGER},
    (ComplaintStatus.ESCALATED, ComplaintStatus.IN_REVIEW): {Role.MANAGER}
}

CLOSABLE = {
    ComplaintStatus.OPEN,
    ComplaintStatus.ESCALATED,
    ComplaintStatus.IN_REVIEW,
    ComplaintStatus.PENDING_APPROVAL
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