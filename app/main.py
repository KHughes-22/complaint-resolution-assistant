import logging
from postgrest.exceptions import APIError
from fastapi import FastAPI, HTTPException
from src.schema.complaint import NewComplaint
from src.services.complaint_service import ComplaintService
from data.database_manager import DatabaseManager
from httpx import RequestError 
from app.models.client import supabase
from src.domain.errors import *

logger = logging.getLogger(__name__)
app = FastAPI(title="Banking Rag")
db = DatabaseManager()
complaint_service = ComplaintService(db)

#connects HTTP GET requests at /health
@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/customer/{customer_id}")
def get_customer(customer_id:str):
    """ Retrieve a customer by their customer ID.

    args:
        customer_id: A customer's unquie ID to retrieve customer information.

    returns:
        A dictonary containing the matching customer record.
    """
    return exception_handling(
        lambda: complaint_service.get_customer(customer_id), 'Customer'
    )

@app.get("/customer/account/{customer_id}")
def get_account(customer_id:str):
    return exception_handling(
        lambda: complaint_service.get_accounts(customer_id), 'Customer'
    )

@app.get("/complaint/{complaint_id}")
def get_complaint(complaint_id: str):
    return exception_handling(
        lambda: complaint_service.get_complaint(complaint_id), 'Complaint'
    )

@app.post("/complaints", status_code=201)
def create_complaint(new_complaint: NewComplaint):
    complaint_service.add_complaint(new_complaint)

@app.put("/complaints/{complaint_id}")
def update_complaint(complaint_id: str, complaint: NewComplaint):
    pass
    