"""FastMCP adapters for the three existing read-only FastAPI operations."""

import json
import os
from pathlib import Path
from typing import Annotated
from urllib.parse import quote

import httpx
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_http_headers
from jsonschema import Draft202012Validator, ValidationError
from pydantic import Field

API_BASE_URL = os.getenv(
    "BANKING_API_BASE_URL",
    "http://127.0.0.1:8000",
)
MCP_DIRECTORY = Path(__file__).resolve().parent
PROJECT_DIRECTORY = MCP_DIRECTORY.parents[2]

SCHEMA_PATH = Path(
    os.getenv(
        "MCP_SCHEMA_PATH",
        str(MCP_DIRECTORY / "mcp_tool_schemas.json"),
    )
)

with SCHEMA_PATH.open(encoding="utf-8") as file:
    schema_document = json.load(file)

tool_contracts = {}
for entry in schema_document["tools"]:
    tool_contracts[entry["name"]] = entry
    Draft202012Validator.check_schema(entry["inputSchema"])
    Draft202012Validator.check_schema(entry["outputSchema"])

mcp = FastMCP("Banking Investigation Tools")


def get_actor_headers() -> dict:
    """Read caller context from HTTP headers, never model tool arguments."""
    incoming_headers = get_http_headers()
    headers = {}

    for name in ["x-actor-id", "x-actor-role", "x-actor-type"]:
        value = incoming_headers.get(name)
        if not value:
            raise ToolError("UNAUTHENTICATED: Missing actor headers.")
        headers[name] = value

    # The existing API checks the values and applies role permissions.
    return headers


async def call_api(tool_name, path, arguments, payload=None):
    """Call an existing API operation and validate its successful result."""
    contract = tool_contracts[tool_name]

    try:
        Draft202012Validator(contract["inputSchema"]).validate(arguments)
    except ValidationError as exc:
        raise ToolError("VALIDATION_ERROR: Invalid tool arguments.") from exc

    headers = get_actor_headers()

    try:
        async with httpx.AsyncClient(
            base_url=API_BASE_URL,
            headers=headers,
            timeout=120,
            trust_env=False,
            follow_redirects=False,
        ) as client:
            if payload is None:
                response = await client.get(path)
            else:
                response = await client.post(path, json=payload)

        response.raise_for_status()
        result = response.json()

    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        messages = {
            401: "UNAUTHENTICATED: Actor headers are missing or invalid.",
            403: "FORBIDDEN: Access denied.",
            404: "NOT_FOUND: The requested record was not found.",
            422: "VALIDATION_ERROR: The API rejected the request.",
            502: "INVALID_RESPONSE: The API returned unusable evidence.",
            503: "SERVICE_UNAVAILABLE: The lookup service is unavailable.",
        }
        message = messages.get(status, "SERVICE_ERROR: The lookup failed.")
        raise ToolError(message) from exc

    except httpx.HTTPError as exc:
        raise ToolError("SERVICE_UNAVAILABLE: Could not reach the API.") from exc

    except ValueError as exc:
        raise ToolError("INVALID_RESPONSE: The API did not return JSON.") from exc

    if tool_name == "search_policy":
        result = {"chunks": result}

    try:
        # Reject non-JSON numeric values such as NaN or infinity.
        json.dumps(result, allow_nan=False)
        Draft202012Validator(contract["outputSchema"]).validate(result)
    except (ValidationError, ValueError, TypeError) as exc:
        raise ToolError("INVALID_RESPONSE: The result failed validation.") from exc

    return result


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
    """Read a customer summary. Use the customer_id returned by get_complaint."""
    return await call_api(
        "get_customer",
        "/customers/" + quote(customer_id, safe=""),
        {"customer_id": customer_id},
    )


@mcp.tool(output_schema=tool_contracts["search_policy"]["outputSchema"])
async def search_policy(
    query: Annotated[str, Field(strict=True, min_length=1, pattern=r"\S")],
    top_k: Annotated[int, Field(strict=True, gt=0)] = 3,
) -> dict:
    """Retrieve permitted policy chunks. Search using the issue, not record IDs."""
    arguments = {"query": query, "top_k": top_k}
    return await call_api(
        "search_policy",
        "/policy/search",
        arguments,
        payload=arguments,
    )


if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=8001,
        path="/mcp",
    )