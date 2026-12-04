"""Discover the Closure MCP and read a complaint. This script performs no writes."""
import argparse
import asyncio
import json
import os

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport


async def check_server(arguments):
    transport = StreamableHttpTransport(
        arguments.url,
        headers={
            "X-Actor-Id": arguments.actor_id,
            "X-Actor-Role": arguments.actor_role,
            "X-Actor-Type": "agent",
        },
    )
    async with Client(transport) as client:
        print("Available tools:")
        for tool in await client.list_tools():
            print("- " + tool.name)

        print("\nCurrent complaint:")
        result = await client.call_tool(
            "get_complaint_for_closure",
            {"complaint_id": arguments.complaint_id},
        )
        print(json.dumps(result.structured_content, indent=2, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--complaint-id", default="CMP001")
    parser.add_argument("--actor-id", default="EMP001")
    parser.add_argument("--actor-role", default="Analyst")
    parser.add_argument(
        "--url",
        default=os.getenv("COMPLAINT_CLOSURE_MCP_URL", "http://127.0.0.1:8004/mcp"),
    )
    asyncio.run(check_server(parser.parse_args()))


if __name__ == "__main__":
    main()
