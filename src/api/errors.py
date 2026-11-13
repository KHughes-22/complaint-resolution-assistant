from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from psycopg import OperationalError
from sqlalchemy.exc import OperationalError as SQLAlchemyOperationalError
from src.domain.errors import DomainError


class ApiError(Exception): 

    """Raised by API dependencies (for example missing actor headers).""" 
    def __init__(self, http_status, code, message): 
        super().__init__(message) 
        self.http_status, self.code, self.message = http_status, code, message 


def error_response(request: Request,http_status: int,code: str,message: str,retryable: bool = False,):
    return JSONResponse(
        status_code=http_status,
        content={
            "error": {
                "code": code,
                "message": message,
                "correlation_id": getattr(
                    request.state, "correlation_id", ""
                ),
                "retryable": retryable,
            }
        },
    )


def install_error_handlers(app: FastAPI):
    @app.exception_handler(OperationalError)
    @app.exception_handler(SQLAlchemyOperationalError)
    # inside install_error_handlers(app), above the 503 handler: 
    @app.exception_handler(DomainError) 
    async def domain_error(request: Request, exc: DomainError): 
        return error_response(request, exc.http_status, exc.code, exc.message,
                               exc.retryable, details=exc.details) 
    
    @app.exception_handler(ApiError) 
    async def api_error(request: Request, exc: ApiError): 
        return error_response(request, exc.http_status, exc.code, exc.message) 
    
    async def database_unavailable(request: Request, exc):
        return error_response(
            request=request,
            http_status=503,
            code="DEPENDENCY_UNAVAILABLE",
            message="Complaint database unavailable.",
            retryable=True,
        ) 