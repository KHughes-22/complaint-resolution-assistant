"""Manual MCP write check: update one complaint, then close it with zero compensation."""
import argparse
import asyncio
import json
import os

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport

from src.domain.models import CLOSABLE, ComplaintStatus, Role, can_transition


async def run_check(arguments):
    headers = {
        "X-Actor-Id": arguments.actor_id,
        "X-Actor-Role": Role.SUPERVISOR.value,
        "X-Actor-Type": "agent",
    }
    updates_transport = StreamableHttpTransport(arguments.updates_url, headers=headers)
    closure_transport = StreamableHttpTransport(arguments.closure_url, headers=headers)
    target = arguments.target_status

    # Connect to both servers before attempting either write.
    async with Client(updates_transport) as updates, Client(closure_transport) as closure:
        response = await updates.call_tool(
            "get_complaint_for_update", {"complaint_id": arguments.complaint_id},
        )
        current = ComplaintStatus(response.structured_content["status"])
        print("Current status: " + current.value)

        if target not in CLOSABLE:
            raise ValueError("The target status is not closable under the current rules.")
        if current != target and not can_transition(current, target, Role.SUPERVISOR):
            raise ValueError(
                f"The current rules do not allow Supervisor to move "
                f"{current.value} to {target.value}. No write was attempted."
            )

        if current != target:
            print("\nUpdating status to " + target.value)
            response = await updates.call_tool("update_complaint_status", {
                "complaint_id": arguments.complaint_id,
                "target_status": target.value,
                "reason": arguments.update_reason,
            })
            print(json.dumps(response.structured_content, indent=2))
        else:
            print("The complaint already has the target status; skipping the status update.")

        response = await closure.call_tool(
            "get_complaint_for_closure", {"complaint_id": arguments.complaint_id},
        )
        if response.structured_content["status"] != target.value:
            raise ValueError("The complaint status changed before closure. Review it before retrying.")

        print("\nClosing complaint with compensation_usd=0")
        response = await closure.call_tool("close_complaint", {
            "complaint_id": arguments.complaint_id,
            "reason": arguments.close_reason,
            "compensation_usd": "0",
        })
        print(json.dumps(response.structured_content, indent=2))

        response = await closure.call_tool(
            "get_complaint_for_closure", {"complaint_id": arguments.complaint_id},
        )
        final_status = response.structured_content["status"]
        print("\nFinal recorded status: " + final_status)
        if final_status != ComplaintStatus.CLOSED.value:
            raise ValueError("Closure was not confirmed by the final read. Review the complaint.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--complaint-id", required=True)
    parser.add_argument("--actor-id", default="EMP001")
    parser.add_argument("--target-status", type=ComplaintStatus, default=ComplaintStatus.UNDER_REVIEW)
    parser.add_argument("--update-reason", default="Terminal test: update complaint status.")
    parser.add_argument("--close-reason", default="Terminal test: close complaint without compensation.")
    parser.add_argument("--updates-url", default=os.getenv("COMPLAINT_UPDATES_MCP_URL", "http://127.0.0.1:8003/mcp"))
    parser.add_argument("--closure-url", default=os.getenv("COMPLAINT_CLOSURE_MCP_URL", "http://127.0.0.1:8004/mcp"))
    arguments = parser.parse_args()
    print(f"This will update and close {arguments.complaint_id} using the Supervisor actor role.")
    try:
        asyncio.run(run_check(arguments))
    except Exception as exc:
        print(f"\nCheck stopped: {type(exc).__name__}: {exc}")
        print("The two writes are separate transactions. Read the complaint and history before retrying.")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
