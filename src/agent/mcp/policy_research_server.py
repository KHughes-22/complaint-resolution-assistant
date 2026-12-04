"""Policy Research MCP tools. Run from the project root with python -m."""

from typing import Annotated

from fastmcp import FastMCP
from pydantic import Field

from src.agent.mcp.api_client import call_api, tool_contracts

mcp = FastMCP("Policy Research")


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


@mcp.tool(output_schema=tool_contracts["get_policy_metadata"]["outputSchema"])
async def get_policy_metadata(
    source_id: Annotated[str, Field(strict=True, min_length=1, pattern=r"\S")],
    version: Annotated[str, Field(strict=True, min_length=1, pattern=r"\S")],
) -> dict:
    """Read metadata for an exact policy source and version the caller can access."""
    arguments = {"source_id": source_id, "version": version}
    return await call_api(
        "get_policy_metadata", "/policy/metadata", arguments, payload=arguments,
    )


@mcp.tool(output_schema=tool_contracts["get_policy_section"]["outputSchema"])
async def get_policy_section(
    source_id: Annotated[str, Field(strict=True, min_length=1, pattern=r"\S")],
    version: Annotated[str, Field(strict=True, min_length=1, pattern=r"\S")],
    section_name: Annotated[str, Field(strict=True, min_length=1, pattern=r"\S")],
) -> dict:
    """Read all stored chunks for a policy section. Copy identifiers from search evidence."""
    arguments = {
        "source_id": source_id,
        "version": version,
        "section_name": section_name,
    }
    return await call_api(
        "get_policy_section", "/policy/section", arguments, payload=arguments,
    )


if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=8002, path="/mcp")
