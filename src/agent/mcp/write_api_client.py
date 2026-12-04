"""Forward Write MCP requests to the existing FastAPI application."""
import os

import httpx
from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_http_headers


API_BASE_URL = os.getenv("BANKING_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def get_actor_headers() -> dict:
    incoming = get_http_headers()
    headers = {}
    for name in ["x-actor-id", "x-actor-role", "x-actor-type"]:
        value = incoming.get(name)
        if not value:
            raise ToolError("UNAUTHENTICATED: Missing actor headers.")
        headers[name] = value
    return headers


async def call_write_api(method: str, path: str, payload: dict | None = None):
    """Make one API request. Do not automatically retry a write."""
    headers = get_actor_headers()
    try:
        async with httpx.AsyncClient(
            base_url=API_BASE_URL,
            headers=headers,
            timeout=120,
            trust_env=False,
            follow_redirects=False,
        ) as client:
            response = await client.request(method, path, json=payload)
    except httpx.RequestError as exc:
        if method != "GET":
            raise ToolError(
                "WRITE_RESULT_UNKNOWN: The API connection failed. Read the complaint "
                "and history before deciding whether to retry."
            ) from exc
        raise ToolError("SERVICE_UNAVAILABLE: Could not reach the API.") from exc

    if not response.is_success:
        message = f"API_ERROR: HTTP {response.status_code}."
        try:
            error = response.json().get("error", {})
            if isinstance(error, dict) and error.get("code") and error.get("message"):
                message = str(error["code"]) + ": " + str(error["message"])
        except (ValueError, AttributeError):
            pass
        if method != "GET" and response.status_code >= 500:
            message += " The write outcome is uncertain; read the complaint before retrying."
        raise ToolError(message)

    try:
        return response.json()
    except ValueError as exc:
        if method != "GET":
            raise ToolError(
                "WRITE_RESULT_UNKNOWN: The API returned no usable JSON. "
                "Read the complaint and history before retrying."
            ) from exc
        raise ToolError("INVALID_RESPONSE: The API did not return JSON.") from exc
