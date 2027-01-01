"""Terminal conversation with approval before delegation to the Write agent."""
import argparse
import asyncio
import json
from uuid import uuid4

from pydantic import ValidationError
from src.agent.workflow import build_workflow, run_workflow, resume_workflow
from src.agent.write_agent.write_models import WriteAction
from src.domain.models import Role


def approval_decisions(reviews, actor_headers):
    decisions = []
    for review in reviews:
        for action in review["action_requests"]:
            if action["name"] != "write_agent":
                raise ValueError("Unexpected approval request")
            try:
                proposal = WriteAction.model_validate(action["args"])
            except ValidationError as exc:
                print("\nInvalid change proposal. It will be rejected.")
                decisions.append({"type": "reject", "message": str(exc)})
                continue
            print("\nProposed change. The Write agent has not started.")
            print(json.dumps(proposal.model_dump(mode="json", exclude_none=True), indent=2))
            print("Actor: " + actor_headers["X-Actor-Id"] + " / " + actor_headers["X-Actor-Role"])
            while True:
                reply = input("Approve or reject? [/new or /exit]: ").strip().lower()
                if reply in {"/new", "/exit"}:
                    return reply
                if reply == "approve":
                    decisions.append({"type": "approve"})
                    break
                if reply == "reject":
                    decisions.append({"type": "reject", "message": "The analyst rejected this change. Do not execute or resubmit it."})
                    break
                print("Enter approve, reject, /new or /exit.")
    return decisions


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--actor-id", default="EMP001")
    roles = []
    for role in Role:
        roles.append(role.value)
    parser.add_argument("--actor-role", default="Analyst", choices=roles)
    arguments = parser.parse_args()
    actor_headers = {
        "X-Actor-Id": arguments.actor_id,
        "X-Actor-Role": arguments.actor_role,
        "X-Actor-Type": "agent",
    }
    graph = build_workflow()
    thread_id = str(uuid4())
    print("Banking Complaint Assistant")
    print("Enter a request. /new starts a new conversation. /exit leaves.")
    while True:
        request = input("\nAnalyst: ").strip()
        if request.lower() in {"/exit", "exit", "quit"}:
            print("Goodbye.")
            return
        if not request:
            continue
        if request.lower() == "/new":
            thread_id = str(uuid4())
            print("New conversation started.")
            continue
        try:
            result = await run_workflow(request, graph, thread_id, actor_headers)
            abandoned = False
            while result["pending_reviews"]:
                decisions = approval_decisions(result["pending_reviews"], actor_headers)
                if decisions == "/exit":
                    print("Goodbye. The pending action was not executed.")
                    return
                if decisions == "/new":
                    thread_id = str(uuid4())
                    print("New conversation started. The pending action was not executed.")
                    abandoned = True
                    break
                result = await resume_workflow(decisions, graph, thread_id)
            if not abandoned:
                print("\nSupervisor answer:")
                print(result["answer"])
        except Exception as exc:
            print(f"\nRequest failed: {type(exc).__name__}: {exc}")
            print("If you approved a write, it may already have completed. Read the complaint before retrying.")
            print("Type /new to start a fresh conversation.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")
