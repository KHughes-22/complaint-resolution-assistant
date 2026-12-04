"""Complaint Updates MCP: read a complaint and request a status change."""
from typing import Annotated

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field, ValidationError

from src.agent.mcp.write_api_client import call_write_api
from src.api.schemas import (
    COMPLAINT_ID,
    Complaint,
    StatusUpdateRequest,
    StatusUpdateResult,
)
from src.domain.models import ComplaintStatus


mcp = FastMCP("Complaint Updates")
ComplaintId = Annotated[str, Field(pattern=COMPLAINT_ID)]
Reason = Annotated[str, Field(min_length=5, max_length=500)]


@mcp.tool(annotations={"readOnlyHint": True})
async def get_complaint_for_update(complaint_id: ComplaintId) -> Complaint:
    """Read the current complaint before preparing a status change.

    This does not approve a write or determine whether a transition is allowed.
    """
    data = await call_write_api("GET", f"/complaints/{complaint_id}")
    try:
        result = Complaint.model_validate(data)
    except ValidationError as exc:
        raise ToolError("INVALID_RESPONSE: The complaint failed validation.") from exc
    if result.complaint_id != complaint_id:
        raise ToolError("INVALID_RESPONSE: The returned complaint ID did not match.")
    return result


@mcp.tool(annotations={
    "readOnlyHint": False,
    "destructiveHint": True,
    "idempotentHint": False,
})
async def update_complaint_status(
    complaint_id: ComplaintId,
    target_status: ComplaintStatus,
    reason: Reason,
) -> StatusUpdateResult:
    """Execute a status change after the calling application's human approval.

    FastAPI and the complaint service enforce the current role and transition rules.
    Copy the complaint ID, target status and reason from the approved action.
    Do not repeat the call merely because confirmation is missing; read the record first.
    """
    request = StatusUpdateRequest(target_status=target_status, reason=reason)
    data = await call_write_api(
        "PATCH",
        f"/complaints/{complaint_id}/status",
        request.model_dump(mode="json"),
    )
    try:
        result = StatusUpdateResult.model_validate(data)
    except ValidationError as exc:
        raise ToolError(
            "WRITE_RESULT_UNKNOWN: The API response failed validation. "
            "Read the complaint and history before retrying."
        ) from exc
    if result.complaint_id != complaint_id or result.status != target_status:
        raise ToolError(
            "WRITE_RESULT_UNKNOWN: The API result did not match the requested change. "
            "Read the complaint and history before retrying."
        )
    return result


if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=8003)
