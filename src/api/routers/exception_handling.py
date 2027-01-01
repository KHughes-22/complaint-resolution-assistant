from postgrest.exceptions import APIError
from fastapi import FastAPI, HTTPException
from httpx import RequestError 
from src.domain.errors import *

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
        #logger.info("%s retrieved successfully", resource)
    except APIError:
        #logger.exception("%s database query failed", resource)
        raise HTTPException(
            status_code=500,
            detail=f"Unable to retrieve {resource} from database"
        ) from None
    except RequestError:
        #logger.exception("Unable to connect to Supabase")
        raise HTTPException(
            status_code=503,
            detail=f"{resource} service temporarily unavailable"
        ) from None
    except NotFound:
        raise HTTPException(
        status_code=NotFound.http_status,
        detail=f"{resource} not found"
        )
    except InvalidTransition:
        #logger.exception("Unable to transition complaint status")
        raise HTTPException(
            status_code=InvalidTransition.http_status,
            detail=InvalidTransition.code
        )
    except ApprovalRequired:
        #logger.exception("User Does not Have appropriate privleges")
        raise HTTPException(
            status_code=ApprovalRequired.http_status,
            detail=ApprovalRequired.code
        )
    except ForbiddenRole:
        #logger.exception("Role does not have access")
        raise HTTPException(
            status_code=ForbiddenRole.http_status,
            detail=ForbiddenRole.code
        )

    return result