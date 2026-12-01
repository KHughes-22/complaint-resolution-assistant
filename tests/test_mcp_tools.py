"""Independent MCP tool checks. No running API, model or database is required."""

import json

import httpx
import pytest
import pytest_asyncio
from fastmcp import Client

from src.agent.mcp import server


@pytest.fixture
def complaint():
    return {
        "complaint_id": "CMP001",
        "customer_id": "CUS001",
        "category": "Fee Dispute",
        "customer_narrative": "Unexpected overdraft fee",
        "status": "OPEN",
        "history": [],
        "linked_service_requests": [],
    }


@pytest.fixture
def customer():
    return {
        "customer_id": "CUS001",
        "first_name": "Example",
        "last_name": "Customer",
        "segment": "Retail",
    }


@pytest.fixture
def chunks():
    return [{
        "chunk_id": "chunk_001",
        "text": "Collect the applicable fee terms and transaction evidence.",
        "score": 0.8,
        "metadata": {
            "source_id": "KB-003",
            "title": "Example Fee Playbook",
            "section_name": "Investigation",
            "version": "2",
            "access_label": "Internal",
            "status": "Approved",
        },
    }]


@pytest.fixture
def api(monkeypatch):
    """Replace only backend HTTP calls and the incoming actor headers."""
    state = {
        "requests": [],
        "responses": {},
        "headers": {
            "x-actor-id": "EMP001",
            "x-actor-role": "Analyst",
            "x-actor-type": "agent",
        },
        "failure": None,
    }
    real_client = httpx.AsyncClient

    def respond(request):
        state["requests"].append(request)

        if state["failure"] is not None:
            raise state["failure"]("Backend unavailable", request=request)

        key = (request.method, request.url.path)
        return state["responses"][key]

    def make_client(**kwargs):
        return real_client(
            **kwargs,
            transport=httpx.MockTransport(respond),
        )

    def incoming_headers():
        return dict(state["headers"])

    monkeypatch.setattr(server.httpx, "AsyncClient", make_client)
    monkeypatch.setattr(server, "get_http_headers", incoming_headers)
    return state


@pytest_asyncio.fixture
async def client(api):
    # This uses the real FastMCP server through its in-memory MCP transport.
    async with Client(server.mcp) as connection:
        yield connection


def error_text(result):
    messages = []
    for block in result.content:
        if block.type == "text":
            messages.append(block.text)
    return "\n".join(messages)


@pytest.mark.asyncio
async def test_only_three_read_tools_are_exposed(client):
    tools = await client.list_tools()
    names = set()
    for tool in tools:
        names.add(tool.name)
    assert names == {"get_complaint", "get_customer", "search_policy"}


@pytest.mark.asyncio
async def test_get_complaint_returns_api_data(client, api, complaint):
    api["responses"][("GET", "/complaints/CMP001")] = httpx.Response(
        200, json=complaint,
    )
    result = await client.call_tool("get_complaint", {"complaint_id": "CMP001"})
    assert result.structured_content == complaint
    assert len(api["requests"]) == 1


@pytest.mark.asyncio
async def test_get_customer_returns_api_data(client, api, customer):
    api["responses"][("GET", "/customers/CUS001")] = httpx.Response(
        200, json=customer,
    )
    result = await client.call_tool("get_customer", {"customer_id": "CUS001"})
    assert result.structured_content == customer
    assert len(api["requests"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("returned_chunks", ["populated", "empty"])
async def test_policy_search_returns_chunks(client, api, chunks, returned_chunks):
    expected = chunks if returned_chunks == "populated" else []
    api["responses"][("POST", "/policy/search")] = httpx.Response(
        200, json=expected,
    )
    result = await client.call_tool("search_policy", {"query": "Unexpected fee"})
    assert result.structured_content == {"chunks": expected}
    request = api["requests"][0]
    assert json.loads(request.content) == {"query": "Unexpected fee", "top_k": 3}


@pytest.mark.asyncio
async def test_policy_search_accepts_top_k_one(client, api):
    api["responses"][("POST", "/policy/search")] = httpx.Response(200, json=[])
    await client.call_tool("search_policy", {"query": "Fee", "top_k": 1})
    assert json.loads(api["requests"][0].content)["top_k"] == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("name, arguments", [
    ("get_complaint", {"complaint_id": "invalid"}),
    ("get_complaint", {}),
    ("get_customer", {"customer_id": "CUST001"}),
    ("get_customer", {}),
    ("search_policy", {"query": ""}),
    ("search_policy", {"query": "   "}),
    ("search_policy", {"query": "Fee", "top_k": 0}),
    ("search_policy", {"query": "Fee", "top_k": -1}),
    ("search_policy", {"query": "Fee", "top_k": True}),
    ("search_policy", {"complaint_narrative": "Fee", "issue": "Fee Dispute"}),
    ("search_policy", {"query": "Fee", "authorized_access_labels": ["Restricted"]}),
    ("get_customer", {"customer_id": "CUS001", "role": "Manager"}),
])
async def test_invalid_arguments_do_not_call_api(client, api, name, arguments):
    result = await client.call_tool(name, arguments, raise_on_error=False)
    assert result.is_error
    assert api["requests"] == []


@pytest.mark.asyncio
async def test_actor_headers_are_forwarded_per_call(client, api, customer):
    api["responses"][("GET", "/customers/CUS001")] = httpx.Response(200, json=customer)
    for actor_id in ["EMP001", "EMP002"]:
        api["headers"]["x-actor-id"] = actor_id
        await client.call_tool("get_customer", {"customer_id": "CUS001"})
        forwarded = api["requests"][-1].headers
        assert forwarded["x-actor-id"] == actor_id
        assert forwarded["x-actor-role"] == "Analyst"
        assert forwarded["x-actor-type"] == "agent"


@pytest.mark.asyncio
@pytest.mark.parametrize("missing_header", ["x-actor-id", "x-actor-role", "x-actor-type"])
async def test_missing_identity_does_not_call_api(client, api, missing_header):
    del api["headers"][missing_header]
    result = await client.call_tool(
        "get_customer", {"customer_id": "CUS001"}, raise_on_error=False,
    )
    assert result.is_error
    assert "UNAUTHENTICATED" in error_text(result)
    assert api["requests"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("status, expected_error", [
    (401, "UNAUTHENTICATED"),
    (403, "FORBIDDEN"),
    (404, "NOT_FOUND"),
    (422, "VALIDATION_ERROR"),
    (502, "INVALID_RESPONSE"),
    (503, "SERVICE_UNAVAILABLE"),
    (500, "SERVICE_ERROR"),
])
async def test_api_errors_are_tool_errors(client, api, status, expected_error):
    api["responses"][("GET", "/customers/CUS001")] = httpx.Response(
        status, json={"error": "PRIVATE_BACKEND_DETAIL"},
    )
    result = await client.call_tool(
        "get_customer", {"customer_id": "CUS001"}, raise_on_error=False,
    )
    assert result.is_error
    assert expected_error in error_text(result)
    assert "PRIVATE_BACKEND_DETAIL" not in error_text(result)


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [httpx.ConnectError, httpx.ReadTimeout])
async def test_connection_failure_is_not_empty_evidence(client, api, failure):
    api["failure"] = failure
    result = await client.call_tool(
        "search_policy", {"query": "Fee"}, raise_on_error=False,
    )
    assert result.is_error
    assert "SERVICE_UNAVAILABLE" in error_text(result)


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["missing_field", "extra_field", "not_json"])
async def test_invalid_customer_response_is_rejected(client, api, customer, kind):
    if kind == "missing_field":
        del customer["segment"]
    if kind == "extra_field":
        customer["account_balance"] = 1000
    if kind == "not_json":
        response = httpx.Response(200, text="Not JSON")
    else:
        response = httpx.Response(200, json=customer)
    api["responses"][("GET", "/customers/CUS001")] = response
    result = await client.call_tool(
        "get_customer", {"customer_id": "CUS001"}, raise_on_error=False,
    )
    assert result.is_error
    assert "INVALID_RESPONSE" in error_text(result)


@pytest.mark.asyncio
async def test_policy_chunk_without_access_label_is_rejected(client, api, chunks):
    del chunks[0]["metadata"]["access_label"]
    api["responses"][("POST", "/policy/search")] = httpx.Response(200, json=chunks)
    result = await client.call_tool(
        "search_policy", {"query": "Fee"}, raise_on_error=False,
    )
    assert result.is_error
    assert "INVALID_RESPONSE" in error_text(result)
