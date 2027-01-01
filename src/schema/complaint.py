from pydantic import BaseModel

class NewComplaint(BaseModel):
    complaint_id:           str
    customer_id:            str
    account_id:             str | None = None
    channel:                str
    category:               str
    customer_narrative:     str
    priority:               str
    status:                 str
    created_at:             None = None
    assigned_employee_id:   str | None = None 

class ComplaintSummary(BaseModel):
    complaint_id: str
    customer_id: str
    category: str
    customer_narrative: str
    status: str