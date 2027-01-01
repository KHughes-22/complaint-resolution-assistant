"""Complaint Closure MCP: read the current complaint and request closure."""
from decimal import Decimal
from typing import Annotated

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field, ValidationError

from src.agent.mcp.write_api_client import call_write_api
from src.api.schemas import (
    COMPLAINT_ID,
    CloseComplaintRequest,
    CloseComplaintResult,
    Complaint,
    Resolution,
)
from src.domain.models import ComplaintStatus


mcp = FastMCP("Complaint Closure")
ComplaintId = Annotated[str, Field(pattern=COMPLAINT_ID)]
Reason = Annotated[str, Field(min_length=5, max_length=500)]
Compensation = Annotated[Decimal, Field(ge=0)]


@mcp.tool(annotations={"readOnlyHint": True})
async def get_complaint_for_closure(complaint_id: ComplaintId) -> Complaint:
    """Read the current complaint before preparing a closure.

    This read is not approval to close. FastAPI applies the current closure rules.
    """
    data = await call_write_api("GET", f"/complaints/{complaint_id}")
    try:
        result = Complaint.model_validate(data)
    except ValidationError as exc:
        raise ToolError("INVALID_RESPONSE: The complaint failed validation.") from exc
    if result.complaint_id != complaint_id:
        raise ToolError("INVALID_RESPONSE: The returned complaint ID did not match.")
    return result

"""
able to overwrite data.
"""
@mcp.tool(annotations={
    "readOnlyHint": False,
    "destructiveHint": True,
    "idempotentHint": False,
})
async def close_complaint(
    complaint_id: ComplaintId,
    reason: Reason,
    compensation_usd: Compensation = Decimal("0"),
) -> CloseComplaintResult:
    """Execute the exact closure reviewed and approved by the calling application.

    FastAPI enforces caller role, closable status and its compensation approval rule.
    Human confirmation does not override an API rejection or APPROVAL_REQUIRED.
    Do not invent a closure reason or compensation amount.
    """
    request = CloseComplaintRequest(
        resolution=Resolution(compensation_usd=compensation_usd),
        reason=reason,
    )
    data = await call_write_api(
        "POST",
        f"/complaints/{complaint_id}/close",
        request.model_dump(mode="json"),
    )
    try:
        result = CloseComplaintResult.model_validate(data)
    except ValidationError as exc:
        raise ToolError(
            "WRITE_RESULT_UNKNOWN: The API response failed validation. "
            "Read the complaint and history before retrying."
        ) from exc
    if result.complaint_id != complaint_id or result.status != ComplaintStatus.CLOSED:
        raise ToolError(
            "WRITE_RESULT_UNKNOWN: The API result did not match the requested closure. "
            "Read the complaint and history before retrying."
        )
    return result


if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=8004)
