from app.database.client import supabase

def get_account(account_id: str):
    return(
        supabase.table("account")
        .select("*")
        .eq("account_id", account_id)
        .execute()
    ).data