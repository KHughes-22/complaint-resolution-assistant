"""Complaint Records MCP tools. Run from the project root with python -m."""

from typing import Annotated
from urllib.parse import quote

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

from src.agent.mcp.api_client import call_api, tool_contracts

mcp = FastMCP("Complaint Records")


@mcp.tool(output_schema=tool_contracts["get_complaint"]["outputSchema"])
async def get_complaint(
    complaint_id: Annotated[str, Field(strict=True, pattern=r"^CMP[0-9]{3}$")],
) -> dict:
    """Read a complaint, linked customer ID, history and linked service requests."""
    return await call_api(
        "get_complaint",
        "/complaints/" + quote(complaint_id, safe=""),
        {"complaint_id": complaint_id},
    )


@mcp.tool(output_schema=tool_contracts["get_customer"]["outputSchema"])
async def get_customer(
    customer_id: Annotated[str, Field(strict=True, pattern=r"^CUS[0-9]{3}$")],
) -> dict:
    """Read a customer summary by ID. For a complaint, use its returned customer_id."""
    return await call_api(
        "get_customer",
        "/customers/" + quote(customer_id, safe=""),
        {"customer_id": customer_id},
    )


@mcp.tool(output_schema=tool_contracts["get_accounts"]["outputSchema"])
async def get_accounts(
    customer_id: Annotated[str, Field(strict=True, pattern=r"^CUS[0-9]{3}$")],
) -> dict:
    """Read linked customer account summaries, not balances or transaction history.

    Use the exact customer_id returned by get_complaint. A customer lookup
    does not establish identity verification.
    """
    result = await call_api(
        "get_accounts",
        "/customers/" + quote(customer_id, safe="") + "/accounts",
        {"customer_id": customer_id},
    )

    if result["customer_id"] != customer_id:
        raise ToolError("INVALID_RESPONSE: Account customer did not match the request.")

    for account in result["accounts"]:
        if account["customer_id"] != customer_id:
            raise ToolError("INVALID_RESPONSE: An account belonged to a different customer.")

    return result


if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=8001, path="/mcp")
