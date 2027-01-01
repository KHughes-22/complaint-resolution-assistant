"""Request and response models (Exercise 3.2.2). Field names, enums and patterns 

follow openapi v2.2.0. Response models list ONLY contract fields, so nothing extra 

(email, risk_category, balances) can leak even if a repository returns it.""" 

from datetime import date, datetime 
from decimal import Decimal 
from typing import Annotated, List, Optional 
from pydantic import BaseModel, ConfigDict, Field 
from src.domain.models import Category, Channel, ComplaintStatus, Priority 



CUSTOMER_ID = r"^CUS[0-9]{3}$" 
ACCOUNT_ID = r"^A[0-9]{5}$" 
COMPLAINT_ID = r"^CMP[0-9]{3}$" 
EVIDENCE_REF = (r"^(CP[0-9]{6}|C[0-9]{4}|A[0-9]{5}|(KB-[0-9]{3}|BUL-[0-9]{4}-[0-9]{2})#c[0-9]{3}" 
                r"|NOTE-[0-9]{6}|APR-[0-9]{6})$") 

  
class Strict(BaseModel): 
    model_config = ConfigDict(extra="forbid")   # unknown fields -> 422 VALIDATION_ERROR 

  
class Customer(Strict): 
    customer_id: str
    first_name: str 
    last_name: str 
    segment: str 

class StatusUpdateRequest(Strict): 
    target_status: ComplaintStatus 
    reason: str = Field(min_length=5, max_length=500) 


class AccountSummary(Strict):
    account_id: str
    customer_id: str
    account_type: str
    status: str


class AccountList(Strict):
    customer_id: str
    accounts: list[AccountSummary]

class StatusHistoryRow(Strict):
    status_history_id: int
    new_status: str
    comments: str = Field(min_length=5, max_length=500)

class ServiceRequest(Strict):
    request_id: str
    request_type: str
    status: str

class Complaint(Strict):
    complaint_id: str
    customer_id: str
    category: str
    customer_narrative: str = Field(min_length=5, max_length=500)
    status: str
    history: list[StatusHistoryRow]
    linked_service_requests: list[ServiceRequest]

class ComplaintSummary(Strict):
    complaint_id: str
    customer_id: str
    category: str
    customer_narrative: str = Field(min_length=5, max_length=500)
    status: str


#this class could also be review_decision. cannot find contract with rules for these
class StatusUpdateResult(Strict):
    complaint_id: str
    previous_status: ComplaintStatus
    status: ComplaintStatus
    changed_by: str | None
    changed_at: datetime
    audit_event_id: str


class Resolution(Strict):
    compensation_usd: Decimal = Field(default=Decimal("0"), ge=0)

class CloseComplaintRequest(Strict):
    resolution: Resolution
    reason: str = Field(min_length=5, max_length=500)

class CloseComplaintResult(Strict):
    complaint_id: str
    previous_status: ComplaintStatus
    status: ComplaintStatus
    closed_by: str | None
    approval_id: str | None = None
    audit_event_id: str