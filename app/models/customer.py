from app.database.client import supabase

def get_customer(customer_id: str):
    return (
        supabase.table("customer")
        .select("*")
        .eq("customer_id", customer_id)
        .execute()
    ).data