# MCP Tool Contracts

## Requirement Review

### Purpose

Expose the existing investigation lookup tools through MCP. Reuse the existing FastAPI endpoints, services and response models.

This document defines the implemented MCP tool boundary, based on Exercises 5.3.1 and 5.3.2 and the approved tool catalogue.

### Inputs

- Tool catalogue from Exercise 5.1.2.
- Supplied mock system contract template.
- Existing request and response models.
- Current investigation workflow and the two new exact policy lookups.

The six read tools are split between two FastMCP server processes. Other application tools are not exposed by these servers.

### Current Scope

| MCP server | Tool | Existing endpoint | Successful result |
|---|---|---|---|
| Complaint Records | `get_complaint` | `GET /complaints/{complaint_id}` | Complaint details, linked customer ID, history and linked service requests |
| Complaint Records | `get_customer` | `GET /customers/{customer_id}` | Customer summary |
| Complaint Records | `get_accounts` | `GET /customers/{customer_id}/accounts` | Account summaries for that customer |
| Policy Research | `search_policy` | `POST /policy/search` | Retrieved policy evidence chunks and metadata |
| Policy Research | `get_policy_metadata` | `POST /policy/metadata` | Stored document metadata for a source and version |
| Policy Research | `get_policy_section` | `POST /policy/section` | All stored chunks for an exact section and version |

### Template Differences

- Use `/policy/search` instead of `/policy/query`. The investigation needs evidence chunks. `/policy/query` generates an answer.
- Exclude `/cases/{id}/actions`. The current investigation does not change complaint data.
- Include the existing account-summary endpoint as `get_accounts` (T-002).

## MCP Boundary

Use FastMCP in `src/agent/mcp/complaint_records_server.py` and `src/agent/mcp/policy_research_server.py`. Each registers only its three tools. `api_client.py` shares argument validation, actor-header forwarding, API calls, safe errors and output validation. Keep business logic in the existing services.

Together, the two MCP servers expose only the six named tools listed above. Each server routes calls through FastAPI and preserves its validation and access checks. Neither retrieves data directly from a database.

The intended call path is:

1. The agent application discovers the tools through an MCP client and makes them available to LangChain.
2. The agent requests a named MCP tool through that client.
3. The FastMCP server validates the arguments and forwards application-controlled actor headers to the existing FastAPI endpoint.
4. The existing FastAPI operation calls the existing service.
5. The FastMCP server returns the result or a tool error through the MCP client to the agent.

Complaint Records uses HTTP at `http://127.0.0.1:8001/mcp`. Policy Research uses HTTP at `http://127.0.0.1:8002/mcp`. The existing API runs at `http://127.0.0.1:8000`. Store the shared `mcp_tool_schemas.json` beside `api_client.py` in `src/agent/mcp`. `MCP_SCHEMA_PATH` can select another location, and `BANKING_API_BASE_URL` can select the backend API URL. These optional settings are process environment variables; this server does not load a `.env` file.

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
- Keep all six tools read-only. Suggestions require human review.

The current actor headers provide mock identity. They do not verify a user's identity. The existing Search procedure's customer-ID restriction is enforced in its agent wrapper; do not assume a standalone MCP customer call inherits that run-specific restriction. Preserve that restriction in the agent when replacing its HTTP wrappers with MCP tools.

## Tool Behavior

### get_complaint

**Purpose:** Read the complaint under investigation.

**Input:** Required `complaint_id`, matching `^CMP[0-9]{3}$`. Reject additional arguments.

**Behavior:** Call the existing complaint endpoint. Return the fields in the output schema. Do not change complaint data. A status value alone does not explain why a complaint was closed.

**Output:** `complaint_id`, `customer_id`, `category`, `customer_narrative`, `status`, `history` and `linked_service_requests`.

Each history entry contains `status_history_id`, `new_status` and `comments`. Each linked request contains `request_id`, `request_type` and `status`. Empty history and linked-request lists are valid.

**Failure:** Report malformed IDs, identity failures, missing records and service failures. Do not replace a missing complaint with an empty successful object.

### get_customer

**Purpose:** Read a customer summary by customer ID. For a complaint investigation, use its linked customer ID.

**Input:** Required `customer_id`, matching `^CUS[0-9]{3}$`. Reject additional arguments.

**Behavior:** Call the existing customer endpoint. During an investigation, use the customer ID returned by `get_complaint`. Do not guess an ID or read an unrelated customer. If the complaint has no customer ID, stop the required customer lookup and report the missing information.

**Output:** `customer_id`, `first_name`, `last_name` and `segment`. Do not add account balances or other fields outside the response contract.

**Failure:** Report malformed IDs, identity failures, missing records and service failures. Do not invent a customer or treat retrieved customer details as proof that a person's identity was verified.

### get_accounts

**Purpose:** Read account summaries for the customer linked to the complaint.

**Input:** Required `customer_id`, matching `^CUS[0-9]{3}$`. Reject additional arguments.

**Behavior:** Call the existing `GET /customers/{customer_id}/accounts` endpoint.
Forward the application-supplied actor headers. Return only account summary fields.
Reject an outer customer ID or account customer ID that differs from the request.

**Output:** `customer_id` and `accounts`. Each account contains `account_id`,
`customer_id`, `account_type` and `status`. An empty account list is a successful
lookup with no accounts, not a connection failure. Balances, account numbers and
transaction history are outside this response contract.

**Controls:** In an investigation, the Search agent must use the customer ID from
the complaint. Customer linkage does not establish identity verification. The
catalogue's verified-customer precondition is a separate business control; adding
this adapter does not implement or prove an identity-verification process.
The local actor headers remain mock identity. This adapter does not grant new roles.

**Failure:** Invalid arguments, missing actor headers, denied access, absent
customers and service failures remain tool errors. Malformed responses, extra
fields and mismatched customer IDs are rejected before evidence is returned.

### search_policy

**Purpose:** Retrieve policy evidence the actor is authorized to read.

**Input:** Required nonblank `query`. Optional integer `top_k`, greater than zero, default `3`. Reject additional arguments. In particular, `complaint_narrative` and `issue` are not accepted argument names.

**Behavior:** Search using the complaint issue or narrative. Generate the query embedding through the existing embedding service. Use the existing Supabase retrieval operation and access filters. Return at most `top_k` chunks. Do not generate an answer inside this tool.

**Output:** An MCP result object with a `chunks` list, for example `{"chunks": []}`. The existing REST endpoint still returns a list; the MCP adapter wraps that list. Each chunk contains `chunk_id`, `text`, `score` and `metadata`. The score is a similarity value between -1 and 1; it is not a probability that an answer is correct.

Metadata contains `source_id`, `title`, `section_name`, `version` and `access_label`. The schema also permits `status` as an optional string or null. Preserve status when supplied. Do not treat a document marked `Superseded` as current policy.

An empty `chunks` list is a successful search with no returned evidence. It is not a service error and does not authorize the model to invent an answer.

**Failure:** Report invalid arguments, denied access, embedding or database failures, and results that fail output validation. Do not represent a failed search as an empty successful list.

### get_policy_metadata

**Input:** Required strings `source_id` and `version`. Reject blank values and additional arguments. Require an exact version; do not select a supposedly latest version.

**Behavior:** Read metadata from an access-filtered row in `rag_chunks`. This lookup does not generate embeddings and does not use similarity search. Apply source, version and authorized access-label filters in the database query. Validate the returned metadata again before exposing it.

**Output:** `source_id`, `title`, `version`, `access_label`, `status`, `effective_date` and `document_type`. Missing optional fields are null. Values describe the stored ingestion snapshot; they are not a guarantee that the source document has not changed. Do not infer current approval from a missing status.

**Failure:** Return HTTP 404 when no accessible matching document exists. Use the same message for absent and inaccessible records. Return HTTP 503 on database connection/service failures and HTTP 502 for malformed stored data.

### get_policy_section

**Input:** Required strings `source_id`, `version` and `section_name`. Copy the exact section name from search evidence. This uses `section_name` rather than the earlier suggested `section_slug`, because the current search response already supplies the section name.

**Behavior:** Read all accessible chunks matching the source, version and section name. Paginate so a database response limit does not silently truncate the section. Order the final chunks by the numeric part of their existing `chunk_001` style IDs. This ordering relies on the current ingestion's incrementing IDs.

**Output:** The document metadata fields, `section_name`, and a `chunks` list. Each chunk contains `chunk_id` and `text`. There is no similarity score because this is an exact lookup. Return all stored chunk text; do not claim to reconstruct source material that ingestion did not capture. Overlap, if present in stored chunks, is preserved. Identical section names within one document version cannot be distinguished by this initial interface.

**Failure:** Use HTTP 404 for no accessible matching section, HTTP 503 for database unavailability, and HTTP 502 for invalid chunks or conflicting document metadata. A section response must contain at least one chunk.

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
| Policy search returns an empty list | Return success as `{"chunks": []}` with no evidence. Record the evidence gap in the eventual suggestion. |

Application failures during tool execution must be represented as MCP tool errors with `isError: true`, rather than ordinary successful evidence. MCP protocol failures, such as an unknown tool or a malformed protocol request, use the protocol's error mechanism. HTTP status values above refer to the underlying REST API; they are not MCP JSON-RPC error codes.

Do not add automatic retries in this contract. Any later retry policy must be bounded and documented.

## Investigation Controls

The Search workflow reads the complaint and linked customer, optionally collects required account summaries, and searches policy. It returns original evidence, gaps and errors without a recommendation. The agent middleware controls the investigation procedure; policy research has no customer stages. The MCP server does not itself run that collection loop.

Preserve duplicate-lookup protection, step limits, record boundaries and response validation. Search retains citation metadata directly from retrieval. The later recommendation stage must validate generated citations; matching metadata alone does not verify every factual claim.

Record tool names, arguments, outcomes and the final result in investigation trace evidence. Use synthetic data in submitted traces. Do not include credentials or real customer data.

## Limitations and Handover

- The two server processes are implemented. The existing Search agent still has one MCP connection; updating it to discover both servers is the next integration step. Verify all endpoints against the live application.
- Search exposes account lookup for investigations when `require_accounts=True`. Policy research can use the two exact policy lookups when the server exposes them.
- The identity headers are a local exercise mechanism, not production authentication.
- Role-to-label permissions come from the domain mapping; this contract does not create new permissions.
- Customer details do not replace identity verification or transaction evidence.
- Document status is optional in the current schema. Missing status does not prove a document is current.
- Confirm the FastMCP tool schemas, actor-header forwarding and error behavior against this contract during implementation.
- Capture normal, boundary and failure evidence, update the README and complete the exercise's commit, PR and coach-review handover.

## Server Startup and Migration

Run from the project root in separate terminals:

```bash
./.venv/bin/python -m src.agent.mcp.complaint_records_server
./.venv/bin/python -m src.agent.mcp.policy_research_server
```

Stop the old `src.agent.mcp.server` process before starting Complaint Records on port 8001. Retire the old `server.py` after installing and checking the split. It must not continue advertising all six tools as an alternate endpoint.

The Search client must connect to both URLs with the same application-supplied actor context. A shared JSON schema catalogue does not expose all its entries: only the three decorated tools in each module are registered. Splitting server processes does not itself update the Search agent, remove its step middleware, or implement the new supervisor or Write agent.
