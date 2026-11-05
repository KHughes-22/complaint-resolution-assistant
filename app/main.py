import logging
from postgrest.exceptions import APIError
from fastapi import FastAPI, HTTPException
from app.database.customer import get_customer
from app.database.account import get_account
from app.database.complaint import get_complaint, get_all_customer_complaints, create_customer_complaint
from app.schema.complaint import NewComplaint
from httpx import RequestError


logger = logging.getLogger(__name__)
app = FastAPI()


#connects HTTP GET requests at /health
@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/customer/{customer_id}")
def read_customer(customer_id: str):
    """ Retrieve a customer by their customer ID.

    args:
        customer_id: A customer's unquie ID to retrieve customer information.

    returns:
        A dictonary containing the matching customer record.
    """
    return exception_handling(
        lambda: get_customer(customer_id), 'Customer'
    )

@app.get("/account/{account_id}")
def read_account(account_id: str):
    """ Retrieve a customer's account

    args:
        account_id: The account number associated with the customer.

    returns:
        A dictonary constinaing the matching account record.
    """
    return exception_handling(
        lambda: get_account(account_id), 'Account'
    )

@app.get("/complaint/{complaint_id}")
def read_complaint(complaint_id: str):
    """ Retreive a complaint using complaint id

    args:
        complaint_id: The complaint id associated with a complaint
    
    returns:
        A Dictionary containing the matching complaint record.
    """
    return exception_handling(
        lambda: get_complaint(complaint_id), 'Complaint'
    )

@app.get("/complaint/customer/{customer_id}")
def read_all_customer_complaints(customer_id: str):
    """ Retrieves all customer complaints based on their id

    args:
        customer_id: the customer id associated with the complaints
    
    returns:
        A list of dictionaries containing all customer complaints
    """

    return exception_handling(
        lambda: get_all_customer_complaints(customer_id), 'all customer complaints'
    )

@app.post("/complaint/create_complaint/new_complaint")
def create_complaint(new_complaint: NewComplaint):

    #need to check if error handling can be the same as the get functions.
    return(create_customer_complaint(new_complaint))
    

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
            detail=f"Unable to retrieve {resource.lower()} from database"
        ) from None
    except RequestError:
        logger.exception("Unable to connect to Supabase")
        raise HTTPException(
            status_code=503,
            detail=f"{resource} service temporarily unavailable"
        ) from None

    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"{resource} not found"
        )

    return result