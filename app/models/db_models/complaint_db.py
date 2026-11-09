from app.database.client import supabase
from app.schema.complaint import NewComplaint

def get_complaint(complaint_id: str):
    return(
        supabase.table("complaint")
        .select("*")
        .eq("complaint_id", complaint_id)
        .execute()
    ).data

def get_all_customer_complaints(customer_id: str):
    return(
        supabase.table("complaint")
        .select("*")
        .eq("customer_id", customer_id)
        .execute()
    ).data

def create_customer_complaint(customer_complaint: NewComplaint):
    (
        supabase.table("complaint")
        .insert(customer_complaint.model_dump(mode= "json", exclude_none=True))
        .execute()
    )