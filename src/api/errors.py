from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from psycopg import OperationalError
from sqlalchemy.exc import OperationalError as SQLAlchemyOperationalError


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
    async def database_unavailable(request: Request, exc):
        return error_response(
            request=request,
            http_status=503,
            code="DEPENDENCY_UNAVAILABLE",
            message="Complaint database unavailable.",
            retryable=True,
        )