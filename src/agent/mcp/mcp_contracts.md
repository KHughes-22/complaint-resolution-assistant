# MCP Tool Contracts

## Requirement Review

### Purpose

Expose the existing investigation lookup tools through MCP. Reuse the existing FastAPI endpoints, services and response models.

This document defines the contract for Exercise 5.3.1. Exercise 5.3.2 implements the MCP connection. These requirements do not mean that MCP is already connected.

### Inputs

- Tool catalogue from Exercise 5.1.2.
- Supplied mock system contract template.
- Existing request and response models.
- Current three-tool investigation workflow.

Compare the earlier catalogue with this three-tool scope before handover. Other tools may remain in the application without being exposed by this MCP contract.

### Current Scope

| Tool | Existing endpoint | Successful result |
|---|---|---|
| `get_complaint` | `GET /complaints/{complaint_id}` | Complaint details, linked customer ID, history and linked service requests |
| `get_customer` | `GET /customers/{customer_id}` | Customer summary |
| `search_policy` | `POST /policy/search` | Retrieved policy evidence chunks and metadata |

### Template Differences

- Use `/policy/search` instead of `/policy/query`. The investigation needs evidence chunks. `/policy/query` generates an answer.
- Exclude `/cases/{id}/actions`. The current investigation does not change complaint data.
- Keep account lookup outside the current three-tool scope.

## MCP Boundary

Use FastMCP to implement the server in `src/mcp/server.py`. Register the three tools explicitly. Each tool is a small adapter that calls its existing FastAPI endpoint; keep business logic in the existing services.

The MCP server exposes only the three named tools. It routes each call through the existing FastAPI operation and preserves its validation and access checks. It does not implement a second complaint service or retrieve records directly from the database.

The intended call path is:

1. The agent application discovers the tools through an MCP client and makes them available to LangChain.
2. The agent requests a named MCP tool through that client.
3. The FastMCP server validates the arguments and forwards application-controlled actor headers to the existing FastAPI endpoint.
4. The existing FastAPI operation calls the existing service.
5. The FastMCP server returns the result or a tool error through the MCP client to the agent.

Use HTTP transport for the MCP connection. Keep the FastAPI base URL in application configuration, not in model-selected arguments. The server must not expose a general-purpose URL-fetching tool.

`mcp_tool_schemas.json` defines successful tool arguments and result data. It does not define the entire MCP protocol response envelope. The file is a contract artifact; it does not automatically register tools or enforce permissions.

The implementation must compare these schemas with the tools actually advertised by FastMCP. Use existing response models or explicit output validation so that the advertised results match the contract. If the selected FastMCP version adds a structured-result wrapper, document it and align the MCP contract and client together before handover. Do not silently change the existing REST response shape.

## Identity and Access

- Supply actor identity through application context, not model-selected tool arguments.
- Preserve the existing `X-Actor-Id`, `X-Actor-Role` and `X-Actor-Type` checks when calling FastAPI.
- Forward these headers from the application-supplied MCP request context. Missing headers must not silently fall back to a privileged server identity. Do not share one caller's identity with another caller.
- Use actor type `agent` for software-agent calls. Changing this field alone does not grant permission.
- Resolve permitted policy labels through the existing `Role`, `AccessLabel` and `ROLE_ACCESS_LABELS` definitions.
- Apply policy access restrictions before selecting the returned results.
- Exclude documents with missing or unknown access labels.
- Never let the model select its role, credentials or authorized access labels.
- Keep all three tools read-only. Suggestions require human review.

The current actor headers provide mock identity. They do not verify a user's identity. The current investigation's customer-ID restriction is enforced in its tool wrapper; do not assume a standalone MCP customer call inherits that run-specific restriction. Preserve that restriction in the agent when replacing its HTTP wrappers with MCP tools.

## Tool Behavior

### get_complaint

**Purpose:** Read the complaint under investigation.

**Input:** Required `complaint_id`, matching `^CMP[0-9]{3}$`. Reject additional arguments.

**Behavior:** Call the existing complaint endpoint. Return the fields in the output schema. Do not change complaint data. A status value alone does not explain why a complaint was closed.

**Output:** `complaint_id`, `customer_id`, `category`, `customer_narrative`, `status`, `history` and `linked_service_requests`.

Each history entry contains `status_history_id`, `new_status` and `comments`. Each linked request contains `request_id`, `request_type` and `status`. Empty history and linked-request lists are valid.

**Failure:** Report malformed IDs, identity failures, missing records and service failures. Do not replace a missing complaint with an empty successful object.

### get_customer

**Purpose:** Read the customer linked to the complaint.

**Input:** Required `customer_id`, matching `^CUS[0-9]{3}$`. Reject additional arguments.

**Behavior:** Call the existing customer endpoint. During an investigation, use the customer ID returned by `get_complaint`. Do not guess an ID or read an unrelated customer. If the complaint has no customer ID, stop the required customer lookup and report the missing information.

**Output:** `customer_id`, `first_name`, `last_name` and `segment`. Do not add account balances or other fields outside the response contract.

**Failure:** Report malformed IDs, identity failures, missing records and service failures. Do not invent a customer or treat retrieved customer details as proof that a person's identity was verified.

### search_policy

**Purpose:** Retrieve policy evidence the actor is authorized to read.

**Input:** Required nonblank `query`. Optional integer `top_k`, greater than zero, default `3`. Reject additional arguments. In particular, `complaint_narrative` and `issue` are not accepted argument names.

**Behavior:** Search using the complaint issue or narrative. Generate the query embedding through the existing embedding service. Use the existing Supabase retrieval operation and access filters. Return at most `top_k` chunks. Do not generate an answer inside this tool.

**Output:** A list of chunks. Each chunk contains `chunk_id`, `text`, `score` and `metadata`. The score is a similarity value between -1 and 1; it is not a probability that an answer is correct.

Metadata contains `source_id`, `title`, `section_name`, `version` and `access_label`. The schema also permits `status` as an optional string or null. Preserve status when supplied. Do not treat a document marked `Superseded` as current policy.

An empty list is a successful search with no returned evidence. It is not a service error and does not authorize the model to invent an answer.

**Failure:** Report invalid arguments, denied access, embedding or database failures, and results that fail output validation. Do not represent a failed search as an empty successful list.

## Error Handling

The following table describes the expected handling of the underlying API outcomes. It is a contract for the MCP implementation, not evidence that every mapping has already been implemented or checked.

| Underlying outcome | MCP and agent behavior |
|---|---|
| Invalid ID, blank query, nonpositive `top_k` or extra arguments | Reject the call with a clear validation error. Do not perform the lookup. Existing REST input validation uses HTTP 422. |
| Missing or invalid actor headers, HTTP 401 | Report the identity failure. Do not retry with a different model-selected identity. |
| Access denied, HTTP 403 | Report denied access. Do not broaden permissions or retrieve restricted data through another route. |
| Complaint or customer not found, HTTP 404 | Report the missing record. Do not guess a replacement ID. |
| Dependency unavailable, including HTTP 503 or a connection timeout | Report service unavailability. Do not claim the lookup succeeded. |
| Invalid returned evidence, including HTTP 502 where the route uses it | Reject the unusable result. Do not pass it to generation as validated evidence. |
| Unexpected server error | Return a safe failure message. Do not expose credentials, connection details or raw stack traces. |
| Policy search returns an empty list | Return success with no evidence. Record the evidence gap in the eventual suggestion. |

Application failures during tool execution must be represented as MCP tool errors with `isError: true`, rather than ordinary successful evidence. MCP protocol failures, such as an unknown tool or a malformed protocol request, use the protocol's error mechanism. HTTP status values above refer to the underlying REST API; they are not MCP JSON-RPC error codes.

Do not add automatic retries in this contract. Any later retry policy must be bounded and documented.

## Investigation Controls

The current workflow reads the complaint, reads its linked customer, searches policy and generates a suggestion. The agent middleware controls this sequence. The MCP server does not itself run that investigation loop.

Preserve the current investigation's duplicate-lookup protection, step limit, response validation and citation matching when connecting MCP. Match citations against metadata actually returned by retrieval. Citation matching alone does not verify every factual claim in a generated answer.

Record tool names, arguments, outcomes and the final result in investigation trace evidence. Use synthetic data in submitted traces. Do not include credentials or real customer data.

## Limitations and Handover

- MCP connectivity is not yet implemented.
- The existing investigation uses direct HTTP tool wrappers.
- The identity headers are a local exercise mechanism, not production authentication.
- Role-to-label permissions come from the domain mapping; this contract does not create new permissions.
- Customer details do not replace identity verification or transaction evidence.
- Document status is optional in the current schema. Missing status does not prove a document is current.
- Confirm the FastMCP tool schemas, actor-header forwarding and error behavior against this contract during implementation.
- Capture normal, boundary and failure evidence, update the README and complete the exercise's commit, PR and coach-review handover.
