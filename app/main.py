import logging
from postgrest.exceptions import APIError
from fastapi import FastAPI, HTTPException
from src.schema.complaint import NewComplaint
from src.services.complaint_service import ComplaintService
from src.data.session_manager import DatabaseManager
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
    

def exception_handling(operation, resource: str):
    """ A helper function that handles exceptions throwwn by retrieveing customer information.

    args:
        operation:  A lambda function to retrieve customer information.
        resource:   a string to distinguish between different locations that use the helper function

    returns:
        Specific customer information that is being retrieved
    
    Raises:
        HTTPException: 404 if the customer is not found,
        500 if the database API rejects the query,
        or 503 if the request to Supabase fails.
    """
    try:
        result = operation()
        logger.info("%s retrieved successfully", resource)
    except APIError:
        logger.exception("%s database query failed", resource)
        raise HTTPException(
            status_code=500,
            detail=f"Unable to retrieve {resource} from database"
        ) from None
    except RequestError:
        logger.exception("Unable to connect to Supabase")
        raise HTTPException(
            status_code=503,
            detail=f"{resource} service temporarily unavailable"
        ) from None
    except NotFound:
        raise HTTPException(
        status_code=404,
        detail=f"{resource} not found"
        )

    return result