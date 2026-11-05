import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase_url = os.getenv("SUPABASE_URL")
supabase_secret_key = os.getenv("SUPABASE_KEY")
supabase = create_client(supabase_url, supabase_secret_key)


def get_status_count():
    return(
        supabase.table("complaint_analyst_view")
        .select("category", count= "exact")
        .execute()
    )