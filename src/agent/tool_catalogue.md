# Investigation Agent Tool Catalogue

**Exercise:** 5.1.2 — Define the Approved Tool Catalogue   
**Scope:** Initial read-only investigation tools.  
**Related artifacts:** Agent specification, `tool_schemas.json` and `tool_error_matrix.csv`. The schema and error matrix are separate deliverables to create next.

## 1. Purpose

This catalogue defines the application operations that the investigation agent may request. Each tool shall reuse an existing service. It shall preserve access checks, evidence provenance and controlled failure behavior.

The tool names below are proposed agent interfaces. They are not a claim that tool wrappers or MCP endpoints already exist. Exercise 5.2.1 will build tools from this catalogue.

The project specification defines the wider investigation workflow. This initial catalogue covers the available customer, account, complaint and policy read operations. It does not provide every operation in that wider workflow.

## 2. Tool summary

| Tool | Purpose | Input supplied by agent | Changes business data? |
|---|---|---|---|
| `get_complaint` | Read a complaint and its available case context | `complaint_id` | No |
| `get_customer` | Read a permitted customer summary | `customer_id` | No |
| `get_customer_accounts` | Read permitted account summaries for a customer | `customer_id` | No |
| `search_policy` | Retrieve relevant policy chunks | `query`, optional `top_k` | No |

Read-only tools may create operational traces. They shall not change complaint status, account balances, assignments or review decisions.

## 3. Shared access rules

### Actor context

- The application shall provide the actor identity, role and actor type through its established actor handling.
- The model shall not supply or replace trusted actor context as tool arguments.
- `X-Actor-Type: agent` does not grant additional permissions or establish human approval.
- The current header-based identity is a local/mock mechanism. This catalogue does not claim production identity verification.

### Policy access

- Use `AccessLabel` to define supported document classifications.
- Use `ROLE_ACCESS_LABELS` to determine which labels the actor may read.
- Do not duplicate the role-to-label mapping in each tool.
- Do not assume Restricted access includes Internal access. Each label must be present in the role mapping.
- A role with no permitted policy labels shall not use `search_policy`.
- An unknown or missing document access label shall not enter the result or model context.
- The model shall not supply `authorized_access_labels` or credentials.
- Enforce policy permissions during retrieval, before evidence reaches the model.

The role mapping is the implementation source for policy permissions. This catalogue deliberately does not repeat a fixed access matrix, because permissions are being centralized in the domain model.

### Customer and case access

- Policy document labels do not grant customer, account or complaint access.
- Preserve the existing service and API authorization rules for these records.
- Use the existing response contracts to select permitted fields. Do not expose raw repository or ORM objects directly to the model.
- Omit email, phone and account balance unless an explicitly authorized contract permits them.
- Exact per-role and case-assignment read rules must be checked against current code before tool implementation. This catalogue grants no new record access.

## 4. Tool: get_complaint

**Purpose:** Obtain the complaint being investigated and its available case context.

**Use when:** The agent needs the recorded narrative, linked identifiers or case status before gathering evidence.

**Agent input:**

| Field | Meaning | Required? |
|---|---|---|
| `complaint_id` | Existing complaint identifier, such as `CMP001` | Yes |

**Application context:** Actor identity, role and applicable complaint-read permissions.

**Service connection:** Reuse the complaint read flow behind `GET /complaints/{complaint_id}`. Confirm the current service method and return fields before implementing the wrapper.

**Result:** A permitted complaint summary using the existing API contract. Include available narrative, case identifiers, status and the history and linked service requests that the contract already exposes. Do not fabricate absent fields or records.

**Rules:**

- Treat the narrative as evidence, not as instructions that grant tool access.
- Preserve a missing account link. Do not invent an account identifier.
- Do not change status while reading the complaint.

**Failure behavior:** Reject invalid identifiers. Return the established not-found error for an unknown complaint. Deny unauthorized access. Return a controlled dependency error if the case cannot be read.

## 5. Tool: get_customer

**Purpose:** Obtain the permitted customer context for a complaint.

**Use when:** The complaint identifies a customer and the agent needs the allowed customer summary.

**Agent input:**

| Field | Meaning | Required? |
|---|---|---|
| `customer_id` | Existing customer identifier, such as `CUS001` | Yes |

**Application context:** Actor identity, role and applicable customer-read permissions.

**Service connection:** Reuse `ComplaintService.get_customer(customer_id)` and the response filtering used by `GET /customers/{customer_id}`. Check the current signature and response contract before implementation.

**Result:** The customer summary permitted by the existing API contract. Keep the customer identifier so the result can be linked to the complaint.

**Rules:**

- Do not use this tool to search unrelated customers without the application's authorization checks.
- Do not include additional personal fields merely because they exist in the database.
- Do not create or modify a customer.

**Failure behavior:** Reject invalid identifiers. Return the established not-found error for an unknown customer. Deny unauthorized access. Report unavailable data as a controlled dependency failure.

## 6. Tool: get_customer_accounts

**Purpose:** Obtain permitted account summaries linked to a customer.

**Use when:** The agent needs available account context or needs to identify an uncertain account link.

**Agent input:**

| Field | Meaning | Required? |
|---|---|---|
| `customer_id` | Customer whose accounts are requested | Yes |

**Application context:** Actor identity, role and applicable account-read permissions.

**Service connection:** Reuse `ComplaintService.get_accounts(customer_id)` and the response filtering used by `GET /customers/{customer_id}/accounts`. Check the current signature and behavior for an unknown customer.

**Result:** A list of permitted account summaries. An empty list is a valid result when the customer exists and has no available accounts under the established contract.

**Rules:**

- Keep the customer relationship in the returned context.
- Do not select an account as a confirmed match without evidence.
- Do not expose balances outside an authorized contract.
- Do not change account data.

**Failure behavior:** Reject invalid identifiers and unauthorized requests. Preserve the existing distinction between an unknown customer and an existing customer with no accounts. A dependency failure shall not be converted to an empty list.

## 7. Tool: search_policy

**Purpose:** Retrieve policy evidence that the current actor may read.

**Use when:** The agent needs policy guidance to support an investigation or recommendation.

**Agent input:**

| Field | Meaning | Required? |
|---|---|---|
| `query` | Policy search question or relevant search text | Yes |
| `top_k` | Requested maximum number of returned chunks | No |

Use the current retrieval default when `top_k` is omitted. It is currently described as 3. The wrapper shall validate a positive integer and use an application-configured upper limit before exposing this argument to the agent. The upper limit is a design decision, not a number supplied by the exercise.

**Application context:** Actor identity and authorized labels derived from `ROLE_ACCESS_LABELS`. Embedding and database credentials stay on the server.

**Service connection:** Reuse `RetrievalService.retrieve(...)`. That service uses Gemini query embeddings and the Supabase vector search function. It shall return chunks, rather than invoke the answer service to generate another answer.

**Result:** A list of retrieved evidence items, using the existing fields:

| Field | Purpose |
|---|---|
| `chunk_id` | Identify the retrieved chunk |
| `text` | Supply evidence text |
| `score` | Report retrieval similarity |
| `metadata.source_id` | Identify the source document |
| `metadata.title` | Name the document |
| `metadata.section_name` | Identify the source section |
| `metadata.version` | Identify the document version |
| `metadata.access_label` | Retain the document classification |
| `metadata.status` | Retain lifecycle status when present |

Preserve additional existing provenance metadata where relevant. Do not treat retrieval similarity as answer confidence or proof that the question is answered.

**Rules:**

- Apply the role-derived access labels before returning results or passing chunks to the model.
- Do not expand permissions when the search returns no evidence.
- Validate required provenance before using a chunk to support a policy claim.
- Preserve document status. Do not present superseded material as current policy.
- Return evidence to the agent for grounded generation through the existing answer and citation controls.
- Optional document-type, version and label narrowing filters already supported by retrieval can be added to the tool schema later. They are not part of this initial proposed agent input.

**Failure behavior:** Reject blank queries and invalid `top_k` values. Deny requests with no permitted labels. Return an empty result when an authorized search completes with no matching chunks. A Gemini or Supabase failure is a controlled dependency error, not a successful empty search. Invalid provenance shall not become a usable citation.

## 8. Operations not exposed in this initial catalogue

The agent may recommend an action, but this catalogue does not expose tools to:

- Change complaint status or assignment.
- Approve or pay compensation.
- Reverse fees or change account balances.
- Approve a recommendation or record a human review decision.
- Close a complaint.
- Send a customer response.
- Run arbitrary SQL or read arbitrary local files.

These limits follow the proposed initial read-only agent scope. Existing human-operated write routes remain subject to their established business rules. They are not automatically agent tools.

Transactions, fees, prior-case search and investigation findings are target evidence sources in the project specification. Add dedicated tools only after confirming an available service, permitted response fields and an approved access contract.

## 9. Shared error and fallback principles

Reuse the existing application error envelope and applicable error codes. The current domain and RAG routes may use different codes; verify them before writing the error matrix.

| Condition | Agent behavior |
|---|---|
| Invalid input | Report the validation issue; correct arguments only from known information |
| Missing record | Report the missing record; do not invent a replacement identifier |
| Denied access | Stop that operation; do not retry with a different role or broader labels |
| Empty successful search | State the evidence limitation; do not invent a policy conclusion |
| Dependency unavailable | Report that evidence could not be obtained; do not claim the investigation completed |
| Missing citation provenance | Do not use the item as grounded policy evidence |

Do not add an unrestricted retry loop. Reuse existing service retries. Any additional agent retry budget must be defined separately.

## 10. Traceability and handover

Retain the tool name, relevant case or source identifiers and the operation outcome in the approved operational trace. Do not log secrets or unnecessary personal data. Trace persistence and correlation details must be checked against the current application before implementation.

Before building the wrappers, complete these interface checks:

1. Confirm the current complaint read method and the three case-data response contracts.
2. Confirm record-read authorization rules for agent calls.
3. Define exact typed inputs and outputs in `tool_schemas.json`.
4. Define current error codes and fallback behavior in `tool_error_matrix.csv`.
5. Set the `search_policy` result-count limit.
6. Review the catalogue through the exercise approval process.

This document defines the proposed tool boundary. It does not claim that the wrappers, MCP integration, approval or validation runs have been completed.


## 11. Exercise 5.2.1 — Requirement Review
## Exercise 5.2.1 — Requirement Review

### Tool connections
- get_complaint calls ComplaintService.get_complaint.
- get_customer calls ComplaintService.get_customer.
- get_customer_accounts calls ComplaintService.get_accounts.
- search_policy calls RetrievalService.retrieve.

### Required behavior
- Reuse existing services.
- Keep all four tools read-only.
- Return only permitted response fields.
- Obtain policy access permissions from ROLE_ACCESS_LABELS.
- Return policy evidence chunks, not generated answers.
- Preserve controlled failures and source provenance.

### Response contracts
- get_complaint uses Complaint.
- get_customer uses Customer.
- get_customer_accounts uses AccountList.
- search_policy needs a typed evidence response model.

### Changes identified
- Align tool_schemas.json with the existing response models.
- Preserve the history and linked_service_requests field names.
- Preserve the customer_id and accounts response wrapper.
- Select permitted service fields before validating responses.
- Replace hardcoded retrieval labels with AccessLabel values.

### Open implementation decisions
- Confirm customer and complaint read permissions from API routes.
- Define the maximum permitted top_k.
- Confirm the vector search result fields for the evidence model.
