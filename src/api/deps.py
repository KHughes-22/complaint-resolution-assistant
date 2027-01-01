"""Shared route dependencies (Exercises 3.2.2 and 3.3.2)."""
import re
from dataclasses import dataclass
from typing import Optional

from fastapi import Header, Request

from src.api.errors import ApiError
from src.domain.models import Role

ACTOR_ID = re.compile(r"^EMP[0-9]{3}$")


@dataclass(frozen=True)
class Actor:
    actor_id: str
    role: Role
    actor_type: str


def get_actor(x_actor_id: Optional[str] = Header(default=None, alias="X-Actor-Id"),
              x_actor_role: Optional[str] = Header(default=None, alias="X-Actor-Role"),
              x_actor_type: Optional[str] = Header(default=None, alias="X-Actor-Type")) -> Actor:
    """Local/mock identity from the X-Actor-* headers (contract v2.2.0).
    All three headers are required; missing or unrecognised -> 401 UNAUTHENTICATED.
    People send X-Actor-Type: human; Sprint 3 agents send agent."""
    if not x_actor_id or not ACTOR_ID.match(x_actor_id):
        raise ApiError(401, "UNAUTHENTICATED", "Missing or invalid X-Actor-Id header.")
    try:
        role = Role(x_actor_role)
    except ValueError:
        raise ApiError(401, "UNAUTHENTICATED", "Missing or invalid X-Actor-Role header.") from None
    if x_actor_type not in ("human", "agent"):
        raise ApiError(401, "UNAUTHENTICATED", "Missing or invalid X-Actor-Type header.")
    return Actor(x_actor_id, role, x_actor_type)


def document_actor_headers(app):
    """The contract marks the three X-Actor-* headers required. get_actor() reads them as
    optional so that a missing one is 401 UNAUTHENTICATED, not 422; this marks them
    required in the exported OpenAPI so docs/openapi.json matches the contract."""
    build = app.openapi

    def openapi():
        if app.openapi_schema is None:
            schema = build()
            for operation in (op for path in schema["paths"].values() for op in path.values()):
                for parameter in operation.get("parameters", []):
                    if parameter["in"] == "header" and parameter["name"].startswith("X-Actor-"):
                        parameter["required"] = True
        return app.openapi_schema

    app.openapi = openapi


def get_service(request: Request):
    return request.app.state.service
