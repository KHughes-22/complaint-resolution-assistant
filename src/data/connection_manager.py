from app.database.client import supabase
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

def test_get_customer(customer_id: str):
    return (
        supabase.table("customer")
        .select("*")
        .eq("customer_id", customer_id)
        .execute()
    ).data

def test_get_account(account_id: str):
    return (
        supabase.table("account")
        .select("*")
        .eq("account_id", account_id)
        .execute()
    ).data

def test_get_complaint(complaint_id: str):
    return (
        supabase.table("complaint")
        .select("*")
        .eq("complaint_id", complaint_id)
        .execute()
    ).data

def test_create_customer_complaint(customer_complaint: NewComplaint):
    (
        supabase.table("complaint")
        .insert(customer_complaint.model_dump(mode= "json", exclude_none=True))
        .execute()
    )

def test_delete_customer_complaint(complaint_id: str):
    (
        supabase.table("complaint")
        .delete()
        .eq("complaint_id", complaint_id)
        .execute()
    )