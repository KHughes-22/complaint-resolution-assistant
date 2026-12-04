"""Read-only connection check. Start FastAPI and both MCP servers first."""
import argparse
import asyncio
import json
import os

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--complaint-id", default="CMP001")
    parser.add_argument("--actor-id", default="EMP001")
    parser.add_argument("--actor-role", default="Analyst")
    args = parser.parse_args()
    headers = {"X-Actor-Id": args.actor_id, "X-Actor-Role": args.actor_role, "X-Actor-Type": "agent"}
    records_url = os.getenv("COMPLAINT_RECORDS_MCP_URL", "http://127.0.0.1:8001/mcp")
    policy_url = os.getenv("POLICY_RESEARCH_MCP_URL", "http://127.0.0.1:8002/mcp")

    async with Client(StreamableHttpTransport(records_url, headers=headers), timeout=120) as records:
        names = {tool.name for tool in await records.list_tools()}
        if names != {"get_complaint", "get_customer", "get_accounts"}:
            raise ValueError(f"Unexpected Complaint Records tools: {names}")
        print("Complaint Records tools:", ", ".join(sorted(names)))
        result = await records.call_tool("get_complaint", {"complaint_id": args.complaint_id})
        complaint = result.structured_content
        print(json.dumps(complaint, indent=2))

    async with Client(StreamableHttpTransport(policy_url, headers=headers), timeout=120) as policies:
        names = {tool.name for tool in await policies.list_tools()}
        if names != {"search_policy", "get_policy_section", "get_policy_metadata"}:
            raise ValueError(f"Unexpected Policy Research tools: {names}")
        print("Policy Research tools:", ", ".join(sorted(names)))
        query = complaint["category"] + ": " + complaint["customer_narrative"]
        result = await policies.call_tool("search_policy", {"query": query, "top_k": 3})
        print(json.dumps(result.structured_content, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
