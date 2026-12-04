"""Shared HTTP adapter and schema validation for the two read MCP servers."""

import json
import os
from pathlib import Path

import httpx
from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_http_headers
from jsonschema import Draft202012Validator, ValidationError


MCP_DIRECTORY = Path(__file__).resolve().parent
API_BASE_URL = os.getenv("BANKING_API_BASE_URL", "http://127.0.0.1:8000")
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
