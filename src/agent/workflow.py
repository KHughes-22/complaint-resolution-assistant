"""Conversation memory and resumable human approval around the supervisor."""
from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import Command

from src.agent.supervisor.basic_supervisor import run_supervisor
from src.agent.observability.telemetry import configure_observability, log_event, observe_workflow


class WorkflowState(TypedDict, total=False):
    analyst_request: str
    messages: Annotated[list[AnyMessage], add_messages]
    answer: str
    actor_headers: dict


async def supervisor_node(state: WorkflowState, config: RunnableConfig):
    print("\nWorkflow: supervisor", flush=True)
    return await run_supervisor(
        analyst_request=state["analyst_request"],
        messages=state.get("messages", []),
        actor_headers=state.get("actor_headers", {}),
        config=config,
    )


def build_workflow():
    configure_observability()
    graph = StateGraph(WorkflowState)
    graph.add_node("supervisor", supervisor_node)
    graph.add_edge(START, "supervisor")
    graph.add_edge("supervisor", END)
    return graph.compile(checkpointer=InMemorySaver())


def pending_reviews(snapshot):
    reviews = []
    for task in snapshot.tasks:
        for interruption in task.interrupts:
            reviews.append(interruption.value)
    return reviews


async def workflow_result(graph, config):
    snapshot = await graph.aget_state(config)
    result = dict(snapshot.values)
    result["pending_reviews"] = pending_reviews(snapshot)
    return result


def record_pending_approvals(snapshot):
    for task in snapshot.tasks:
        for interruption in task.interrupts:
            # Keep checkpoint interrupt IDs, not approval arguments or customer data.
            log_event("approval.requested", approval_id=interruption.id)


async def run_workflow(analyst_request, graph, thread_id, actor_headers):
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = await graph.aget_state(config)
    if snapshot.next:
        raise ValueError("Finish the pending approval or start /new before another request.")
    with observe_workflow("request", thread_id) as span:
        await graph.ainvoke(
            {"analyst_request": analyst_request, "actor_headers": dict(actor_headers), "answer": ""},
            config=config,
        )
        snapshot = await graph.aget_state(config)
        result = await workflow_result(graph, config)
        outcome = "awaiting_approval" if result["pending_reviews"] else "completed"
        span.set_attribute("app.outcome", outcome)
        record_pending_approvals(snapshot)
        log_event("workflow.result", outcome=outcome)
        return result


async def resume_workflow(decisions, graph, thread_id):
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = await graph.aget_state(config)
    if not pending_reviews(snapshot):
        raise ValueError("There is no pending approval in this conversation")
    with observe_workflow("resume", thread_id) as span:
        index = 0
        for task in snapshot.tasks:
            for interruption in task.interrupts:
                requests = interruption.value.get("action_requests", [])
                for request in requests:
                    decision = decisions[index].get("type") if index < len(decisions) else None
                    log_event("approval.decision_submitted", approval_id=interruption.id, decision=decision)
                    index += 1
        await graph.ainvoke(Command(resume={"decisions": decisions}), config=config)
        result = await workflow_result(graph, config)
        span.set_attribute("app.outcome", "awaiting_approval" if result["pending_reviews"] else "completed")
        record_pending_approvals(await graph.aget_state(config))
        log_event("workflow.result", outcome="awaiting_approval" if result["pending_reviews"] else "completed")
        return result
