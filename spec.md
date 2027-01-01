# Exercise 1.3.1: Complaint Spec

## 1. Objective
This is the implementation-ready specification for the complaint intake and triage assistant. It is designed so another human or AI agent can create the full working solution without guessing the business intent, workflow, data model, tasks, or acceptance tests.

**Approval status:** this is a synthetic training specification, not approved bank policy. Treat category labels, priority, matching, escalation, retention, access, notification, and resolution rules below as proposals or questions until their named business owners approve them. Concrete open items are tracked in [`clarification-log.md`](clarification-log.md). No compensation, eligibility, legal, or final complaint decision may be inferred from these examples.

**Sources of truth (in order):**
1. Live database / [`postgres-db-structure-and-seed.sql`](postgres-db-structure-and-seed.sql) for table names, columns, CHECKs, and seed vocabularies.
2. Domain enums and transition/approval rules in `src/domain/`.
3. This document for the completed target product vision (including capabilities not yet coded).
4. Engineering backlog: [`tasks.md`](tasks.md).
5. Implementation sequence: [`plan.md`](plan.md).
6. Open decisions: [`clarification-log.md`](clarification-log.md).

Currency on the wire and in business rules is **USD** (not CAD).

This document is deliberately more detailed than a standard product brief. It combines:
- the business problem and scope,
- the end-to-end user workflow,
- the required data model (aligned to the live schema),
- sample input/output scenarios,
- and the acceptance checks required to confirm the system works.

Engineering implementation tasks and sprint definition of done live in [`tasks.md`](tasks.md). The ordered delivery sequence lives in [`plan.md`](plan.md). Unresolved owner decisions live in [`clarification-log.md`](clarification-log.md).

## 2. Business problem
Bank customers raise complaints across multiple channels: online banking (Web), branch interactions, phone calls, and email. These complaints are often fragmented, inconsistent, and manually processed.

The current process creates several business pain points:
- complaint data arrives in inconsistent formats and language
- customer and account context may be missing or incomplete (`complaint.account_id` is intentionally nullable)
- analysts need to search multiple systems before understanding the issue
- the complaint can be misclassified or routed to the wrong team
- decisions are hard to audit and explain
- response times increase because the analyst has to manually assemble evidence

The business need is to reduce triage time, improve consistency, and provide a structured summary of the complaint so a human reviewer can resolve it confidently.

## 3. Product goal
Create a complaint resolution assistant that:
- ingests complaint text (`customer_narrative`) and metadata (`channel`, identifiers),
- matches the complaint to the relevant customer and account when possible,
- classifies the complaint into a known `priority`,
- extracts core facts from the complaint narrative,
- gathers supporting evidence (policies, transactions, fees, prior cases, investigations),
- produces a summary and recommended next step via `investigation` → `recommendation`,
- records decisions for human review (`review_request` / `review_decision`) and audit (`complaint_status_history`, `audit_log`).

The assistant augments the analyst; it does not make final financial or policy decisions without review.

## 4. In scope and out of scope
### In scope
- complaint intake from free text and structured forms (`POST /complaints` in the target API)
- customer and account matching against `customer` / `account`
- fact extraction from `customer_narrative`
- evidence retrieval from `policy_document` / `policy_section`, `transactions`, `fee`, `service_request`, prior `complaint` rows, and `investigation.findings`
- RAG knowledge-base provenance: every grounded policy answer must prove document (`source_id`), section/chunk, version, and actor access (`access_label`)
- summary generation and recommended next action
- analyst / reviewer override via review workflow
- case status tracking (`complaint.status`) and audit trail

### Out of scope
- automatic compensation approval
- replacing the core enterprise case management platform
- legal interpretation beyond policy-aligned guidance
- fully autonomous closure without human sign-off
- settlement or policy decisions outside the reviewed operational process
- using Restricted knowledge for actors who are not authorized (access filtering is mandatory when RAG is used)

## 5. Users and stakeholders
### Primary users
1. Complaint Analyst (`employee.role = Analyst`)
- receives the complaint
- verifies customer and account details
- reviews system-generated classification and summary
- advances status via allowed transitions (OPEN → IN_PROGRESS / UNDER_REVIEW; IN_PROGRESS → UNDER_REVIEW)
- coordinates next action

2. Reviewer (`employee.role = Reviewer`)
- reviews recommendations via `review_request`
- records `review_decision` (APPROVED, REJECTED, REQUEST_CHANGES, ESCALATED)

3. Supervisor / Manager (`employee.role = Supervisor` or `Manager`)
- reviews escalated or high-risk complaints
- Supervisor closes complaints (including compensation decisions)
- checks quality and SLA compliance

4. Specialist (`employee.role = Specialist`)
- handles specialist-queue routing when recommendations require deep domain work

5. Operations / Customer Care Team
- receives approved complaints for investigation
- resolves the underlying service or customer issue
- updates status and may send `customer_response` rows

### Supporting stakeholders
- compliance and risk teams
- policy owners
- data and analytics teams
- product owners
- audit and governance teams

## 6. End-to-end workflow
The completed system should support the following lifecycle (mapped to live tables):

1. A complaint is submitted by customer, agent, or internal team (`channel`: Branch, Email, Phone, Web).
2. The complaint payload is persisted on `complaint` with `customer_narrative` and metadata.
3. Customer and account matching is attempted; `account_id` may remain null when the complaint is general or identity/fraud style.
4. The complaint is classified into a known `category` and `priority`.
5. Facts are extracted from the narrative; related `transactions`, `fee`, and `service_request` rows are gathered when an account is linked.
6. An `investigation` is opened; findings are recorded.
7. A `recommendation` is produced (optionally with `confidence_score` 0–100).
8. A `review_request` is created; a reviewer records a `review_decision`.
9. Status moves through the controlled lifecycle; every change appends `complaint_status_history` and, in the full product, `audit_log`.
10. A `customer_response` may be sent; Supervisor closes the case when appropriate (compensation rules apply).

```text
intake → match customer/account → classify priority
  → investigation → recommendation → review_request/decision
  → customer_response → RESOLVED/CLOSED
     ↘ complaint_status_history
     ↘ audit_log
```

### Status transition rules (domain)
**PATCH status (non-close), Analyst only:**
| From | To |
|---|---|
| OPEN | IN_PROGRESS |
| OPEN | UNDER_REVIEW |
| IN_PROGRESS | UNDER_REVIEW |

**POST close, Supervisor only**, from: IN_PROGRESS, UNDER_REVIEW, RESOLVED, ESCALATED → CLOSED.

**Compensation:** if `compensation_usd` is **strictly greater than 1000.00 USD**, closure requires an approval path (target: move through `PENDING_APPROVAL` / review tables; baseline API currently raises `APPROVAL_REQUIRED` and does not issue `approval_id`).

## 7. Business rules
The solution must enforce the following rules:
- A complaint must have a unique `complaint_id` (seed form `CMP###`).
- A complaint links to exactly one `customer_id`; it may link to zero or one `account_id` when matching is possible.
- Priority (`Low` / `Medium` / `High` / `Critical`) must reflect risk and customer impact, not only issue type.
- If recommendation `confidence_score` is low or null when uncertain, the system must mark the result for manual review instead of auto-routing.
- Analysts and reviewers must be able to override AI-generated classification and recommendations (`review_decision`).
- Every final decision must be recorded with timestamp, actor, and rationale (`complaint_status_history`, `review_decision`, `audit_log`).
- Sensitive customer data must not be exposed beyond the approved review context (API responses must not leak email, phone, or balance unless a future authorized contract explicitly allows it).
- Actor identity on mutating routes uses `X-Actor-Id` (`EMP###`), `X-Actor-Role`, and `X-Actor-Type` (`human` | `agent`).

## 8. Functional requirements
### FR-1: Intake capture
The system shall accept complaint submissions from supported channels (Branch, Email, Phone, Web) and persist raw complaint data on `complaint` with `channel`, `created_at`, and `customer_narrative`.

### FR-2: Structured metadata extraction
The system shall extract or accept structured metadata including `category`, `channel`, `created_at`, `customer_id`, optional `account_id`, and `customer_narrative` when available.

### FR-3: Customer and account linkage
The system shall attempt to link the complaint to a `customer` record and relevant `account`, and clearly show where a match is missing or uncertain (nullable `account_id`).

### FR-4: Priority assessment
The system shall determine `priority` (Low, Medium, High, Critical) based on customer impact, urgency, risk, and business policy triggers.

### FR-5: Fact extraction
The system shall identify and normalize facts such as issue description, dates, transaction references, impacted product/account, customer impact, expected outcome, and key deviations from normal service — without inventing missing facts.

### FR-6: Evidence retrieval
The system shall retrieve related prior complaints, `service_request` rows, `transactions` / `fee` history, `investigation.findings`, and relevant `policy_document` / `policy_section` text as supporting evidence. When RAG is used over the approved knowledge base, retrieval must:
- search **chunks** (not whole documents only),
- filter by the actor’s allowed `access_label` before results are shown or passed to the LLM,
- return citations that identify `source_id`, section/chunk, and document `version` (see Future schema extensions and planned `document_metadata_model.md` / `vector_index_strategy.md`).

### FR-7: Summary generation
The system shall generate a human-readable summary that includes problem description, category, priority, customer impact, relevant evidence with verifiable citations, and recommended next steps. Grounded policy statements must not appear without citation provenance.

### FR-8: Recommendation engine
The system shall propose likely action paths (internal investigation, specialist routing, contact customer, escalate for compliance review) as `recommendation.recommendation_text` with optional `confidence_score`.

### FR-9: Review and override
The system shall support analyst/reviewer review via `review_request` and `review_decision`, and allow modification of classification, priority, routing, and recommended next steps.

### FR-10: Case status tracking
The system shall maintain lifecycle status values:
OPEN, IN_PROGRESS, UNDER_REVIEW, PENDING_APPROVAL, CHANGES_REQUESTED, ESCALATED, RESOLVED, CLOSED.

### FR-11: Audit trail
The system shall persist status changes on `complaint_status_history` and significant actions on `audit_log` (entity_name, entity_id, action_type, performed_by, details, performed_at).

## 9. Non-functional requirements
### Security and privacy
- Access must be role-based using `employee.role` values: Analyst, Reviewer, Manager, Supervisor, Specialist.
- Personal data must be masked or omitted outside approved claimant/analyst contexts (baseline contract omits email, phone, and balance).
- Sensitive complaint records must be protected according to bank policy and regulatory requirements.
- RAG retrieval must enforce document `access_label` (e.g. Internal, Restricted) so unauthorized actors never receive Restricted chunks. Exact role↔label mapping is an open decision ([`clarification-log.md`](clarification-log.md)).

### Explainability
- Every recommendation must show supporting evidence, rationale, and confidence when available.
- Analysts must be able to inspect evidence sources behind the summary: banking context, prior cases, relational `policy_section` where used, and RAG citations with document identity, section, and version — not opaque vector ids alone.

### Reliability
- Low-confidence outputs must be flagged for manual review.
- The system must fail safely and present a clear error envelope:
  `{ "error": { "code", "message", "correlation_id", "retryable", "details?" } }`.

### Performance
- Complaint intake and triage must be fast enough for live operational use.
- Analysts should not have to wait for a full-case search manually after the assistant has produced a structured summary.

## 9.1 Current baseline (Week 3.2.2)
What the repository already ships — do not confuse with the full target vision above.

**Entry / config**
- App entry: `src/api/main.py` via `create_app()`
- Settings only in `src/config.py` (DB_*, LOG_LEVEL, optional DATABASE_URL)
- Database: `complaint_assistant_db`

**Implemented routes (no `/api/v1` prefix)**
| Method | Path | Notes |
|---|---|---|
| GET | `/health/live` | Process up; no DB |
| GET | `/health/ready` | `SELECT 1`; 503 on DB failure |
| GET | `/customers/{customer_id}` | Requires `X-Actor-*`; `CUS###` |
| GET | `/customers/{customer_id}/accounts` | Account summaries without balance |
| GET | `/complaints/{complaint_id}` | Includes status history + linked service requests |
| PATCH | `/complaints/{complaint_id}/status` | Analyst transitions only; `reason` validated (5–500) but not persisted |
| POST | `/complaints/{complaint_id}/close` | Supervisor only; compensation in USD |

**Actor headers (required on customer/complaint routes)**
- `X-Actor-Id`: `EMP###`
- `X-Actor-Role`: Analyst \| Reviewer \| Manager \| Supervisor \| Specialist
- `X-Actor-Type`: `human` \| `agent`

**ORM tables wired today**
`customer`, `account`, `complaint`, `complaint_status_history`, `service_request`

**Explicit gaps vs target**
- No `POST /complaints` (create) route
- No triage / matching / RAG / LLM services
- No knowledge-base inventory, document/chunk metadata model, or vector index strategy artifacts yet
- No investigation, recommendation, review, policy, or audit_log API surfaces
- `audit_event_id` in status/close responses aliases integer `status_history_id` (does not write `audit_log`)
- `approval_id` is not issued; amounts above USD 1000 raise `APPROVAL_REQUIRED`
- `ServiceRequestSummary.complaint_id` has no ORM column (always null)

## 9.2 Projected API (target)
Beyond the baseline, the completed product should expose (illustrative contracts; live SQL field names must match the schema; RAG citation fields follow the planned metadata model):

| Method | Path | Purpose |
|---|---|---|
| POST | `/complaints/{id}/triage` | Matching + classification + fact extraction + summary (advisory); grounded policy text must include citations |
| GET | `/complaints/{id}/evidence` | Ranked evidence from policies, banking context, prior cases; each RAG hit includes citation provenance and respects `access_label` |
| POST | `/complaints/{id}/investigations` | Create/update `investigation` |
| POST | `/investigations/{id}/recommendations` | Create `recommendation` with optional confidence |
| POST | `/reviews` | Create `review_request` for a recommendation |
| PATCH | `/reviews/{id}` | Record `review_decision` and update request status |
| GET | `/complaints/{id}/audit` | Chronological `complaint_status_history` + `audit_log` |

**Citation object (RAG evidence items):** at minimum `source_id`, document `title`, `version`, `section_name` (or equivalent), and `access_label`. Opaque `chunk_id` alone is not sufficient for compliance.

Error codes already used by the baseline (reuse in target):
`UNAUTHENTICATED`, `NOT_FOUND`, `FORBIDDEN_ROLE`, `INVALID_TRANSITION`, `APPROVAL_REQUIRED`, `DEPENDENCY_UNAVAILABLE`.

## 10. Data model
Schema source of truth: [`postgres-db-structure-and-seed.sql`](postgres-db-structure-and-seed.sql). Do not invent column names that disagree with this schema. IDs are human-readable strings (`CUS###`, `ACC###`, `CMP###`, `EMP###`) except `complaint_status_history.status_history_id` and `audit_log.audit_id` (`BIGSERIAL`).

### 10.1 Identity

#### employee
| Column | Type | Notes |
|---|---|---|
| employee_id | VARCHAR(20) PK | e.g. EMP001 |
| first_name | VARCHAR(80) NOT NULL | |
| last_name | VARCHAR(80) NOT NULL | |
| email | VARCHAR(255) NOT NULL UNIQUE | |
| role | VARCHAR(40) NOT NULL | CHECK: Analyst, Reviewer, Manager, Supervisor, Specialist |

#### customer
| Column | Type | Notes |
|---|---|---|
| customer_id | VARCHAR(20) PK | e.g. CUS001 |
| first_name | VARCHAR(80) NOT NULL | |
| last_name | VARCHAR(80) NOT NULL | |
| email | VARCHAR(255) | nullable |
| phone_number | VARCHAR(30) | nullable |
| segment | VARCHAR(40) NOT NULL | CHECK: Retail, Premier, Business |

#### account
| Column | Type | Notes |
|---|---|---|
| account_id | VARCHAR(20) PK | e.g. ACC001 |
| customer_id | VARCHAR(20) NOT NULL | FK → customer |
| account_number | VARCHAR(40) NOT NULL UNIQUE | |
| account_type | VARCHAR(40) NOT NULL | seed: Chequing, Savings, Business (no CHECK) |
| status | VARCHAR(30) NOT NULL | CHECK: ACTIVE, INACTIVE, CLOSED, RESTRICTED |
| balance | NUMERIC(15,2) NOT NULL DEFAULT 0 | omit from public API unless authorized |
| open_date | DATE NOT NULL | |

### 10.2 Case core

#### complaint
| Column | Type | Notes |
|---|---|---|
| complaint_id | VARCHAR(20) PK | e.g. CMP001 |
| customer_id | VARCHAR(20) NOT NULL | FK → customer |
| account_id | VARCHAR(20) | **nullable** FK → account; general/fraud complaints may omit |
| channel | VARCHAR(30) NOT NULL | seed: Branch, Email, Phone, Web (no DB CHECK; domain enum) |
| category | VARCHAR(80) NOT NULL | seed taxonomy (no DB CHECK; domain enum) |
| customer_narrative | TEXT NOT NULL | original complaint text |
| priority | VARCHAR(20) NOT NULL | CHECK: Low, Medium, High, Critical |
| status | VARCHAR(30) NOT NULL | CHECK: OPEN, IN_PROGRESS, UNDER_REVIEW, PENDING_APPROVAL, CHANGES_REQUESTED, ESCALATED, RESOLVED, CLOSED |
| created_at | TIMESTAMP NOT NULL | |
| assigned_employee_id | VARCHAR(20) | nullable FK → employee |

#### complaint_status_history
| Column | Type | Notes |
|---|---|---|
| status_history_id | BIGSERIAL PK | used as baseline `audit_event_id` |
| complaint_id | VARCHAR(20) NOT NULL | FK → complaint |
| old_status | VARCHAR(30) | nullable |
| new_status | VARCHAR(30) NOT NULL | |
| changed_by | VARCHAR(20) NOT NULL | FK → employee |
| comments | TEXT | |
| status_timestamp | TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP | |

### 10.3 Banking context

#### transactions
| Column | Type | Notes |
|---|---|---|
| transaction_id | VARCHAR(20) PK | |
| account_id | VARCHAR(20) NOT NULL | FK → account |
| transaction_type | VARCHAR(40) NOT NULL | CHECK: DEBIT, CREDIT |
| amount | NUMERIC(15,2) NOT NULL | CHECK ≥ 0 |
| transaction_date | TIMESTAMP NOT NULL | |
| balance_before / balance_after | NUMERIC(15,2) | nullable |
| description | VARCHAR(255) | |

#### fee
| Column | Type | Notes |
|---|---|---|
| fee_id | VARCHAR(20) PK | |
| account_id | VARCHAR(20) NOT NULL | FK → account |
| transaction_id | VARCHAR(20) | nullable FK → transactions |
| fee_type | VARCHAR(80) NOT NULL | seed: Overdraft, Maintenance, Wire, … |
| amount | NUMERIC(15,2) NOT NULL | CHECK ≥ 0 |
| fee_date | TIMESTAMP NOT NULL | |
| reversed | BOOLEAN NOT NULL DEFAULT FALSE | |

#### service_request
| Column | Type | Notes |
|---|---|---|
| request_id | VARCHAR(20) PK | |
| customer_id | VARCHAR(20) NOT NULL | FK → customer |
| account_id | VARCHAR(20) | nullable FK → account |
| request_type | VARCHAR(100) NOT NULL | |
| status | VARCHAR(30) NOT NULL | CHECK: OPEN, IN_PROGRESS, CLOSED |
| created_date | DATE NOT NULL | |
| closed_date | DATE | nullable; CHECK ≥ created_date |

### 10.4 Knowledge

#### policy_document
| Column | Type | Notes |
|---|---|---|
| policy_id | VARCHAR(20) PK | |
| title | VARCHAR(255) NOT NULL | |
| version | VARCHAR(30) NOT NULL | |
| effective_date | DATE NOT NULL | |
| status | VARCHAR(30) NOT NULL | CHECK: ACTIVE, SUPERSEDED, RETIRED, DRAFT |

#### policy_section
| Column | Type | Notes |
|---|---|---|
| section_id | VARCHAR(20) PK | |
| policy_id | VARCHAR(20) NOT NULL | FK → policy_document |
| section_title | VARCHAR(255) NOT NULL | |
| section_text | TEXT NOT NULL | primary structured evidence text today |

### 10.5 Assist / review

#### investigation
| Column | Type | Notes |
|---|---|---|
| investigation_id | VARCHAR(20) PK | |
| complaint_id | VARCHAR(20) NOT NULL | FK → complaint |
| analyst_id | VARCHAR(20) NOT NULL | FK → employee |
| start_date | DATE NOT NULL | |
| end_date | DATE | nullable; CHECK ≥ start_date |
| findings | TEXT | |

#### recommendation
| Column | Type | Notes |
|---|---|---|
| recommendation_id | VARCHAR(20) PK | |
| investigation_id | VARCHAR(20) NOT NULL | FK → investigation |
| recommendation_text | TEXT NOT NULL | |
| confidence_score | NUMERIC(5,2) | nullable; CHECK 0–100 |

#### review_request
| Column | Type | Notes |
|---|---|---|
| review_request_id | VARCHAR(20) PK | |
| complaint_id | VARCHAR(20) NOT NULL | FK → complaint |
| recommendation_id | VARCHAR(20) NOT NULL | FK → recommendation |
| reviewer_id | VARCHAR(20) NOT NULL | FK → employee |
| status | VARCHAR(30) NOT NULL | CHECK: PENDING, UNDER_REVIEW, APPROVED, REJECTED, CHANGES_REQUESTED, ESCALATED |

#### review_decision
| Column | Type | Notes |
|---|---|---|
| decision_id | VARCHAR(20) PK | |
| review_request_id | VARCHAR(20) NOT NULL | FK → review_request |
| decision | VARCHAR(30) NOT NULL | CHECK: APPROVED, REJECTED, REQUEST_CHANGES, ESCALATED |
| decision_reason | TEXT NOT NULL | |
| decision_at | TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP | |

#### customer_response
| Column | Type | Notes |
|---|---|---|
| response_id | VARCHAR(20) PK | |
| complaint_id | VARCHAR(20) NOT NULL | FK → complaint |
| response_text | TEXT NOT NULL | |
| sent_by | VARCHAR(20) NOT NULL | FK → employee |
| sent_date | DATE NOT NULL | |

### 10.6 Compliance

#### audit_log
| Column | Type | Notes |
|---|---|---|
| audit_id | BIGSERIAL PK | |
| entity_name | VARCHAR(60) NOT NULL | polymorphic |
| entity_id | VARCHAR(40) NOT NULL | polymorphic; no typed FK |
| action_type | VARCHAR(40) NOT NULL | |
| performed_by | VARCHAR(20) | nullable FK → employee |
| details | TEXT | |
| performed_at | TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP | |

### 10.7 Future schema extensions RAG provenance (tentative)
These are **not** in the live SQL today. They may be added later without renaming existing tables/columns.

**Two catalogs (relationship TBD):**
- Live SQL `policy_document` / `policy_section` remain the relational SoT for banking seed data (`POL001`, `SEC001`, …).
- The approved RAG knowledge-base catalog (from `knowledge_base_manifest.csv` → planned `knowledge_base_inventory.csv`) may use its own `source_id` values (e.g. `POL-001`) and `access_label` (Internal / Restricted). How these catalogs relate is an open decision — see [`clarification-log.md`](clarification-log.md). Do not silently merge them.

Detailed field tables, validation, access filtering, and citation mapping belong in planned [`document_metadata_model.md`](document_metadata_model.md). Index strategy belongs in planned [`vector_index_strategy.md`](vector_index_strategy.md). Requirements summary:

#### Document-level metadata (KB catalog)
| Field | Purpose |
|---|---|
| source_id | Unique document identifier in the KB inventory |
| title | Document title |
| version | Document version string |
| effective_date | Date the document becomes active |
| document_type | e.g. Procedure, Guide, Matrix, Guidance |
| access_label | e.g. Internal, Restricted |
| filename | Physical file name in the KB store |
| checksum | Detect content changes even if version was not bumped (e.g. SHA-256) |
| ingestion_date | Date added to the knowledge base |

#### Chunk-level metadata (`knowledge_chunk` / embeddings)
RAG searches **chunks**, not whole documents only.

| Field | Purpose |
|---|---|
| chunk_id | Unique chunk identifier (e.g. `{source_id}-CHUNK-{nnn}`) |
| source_id | Parent document id |
| section_name | Heading / section within the document |
| sequence_number | Position within the document |
| text | Chunk content used for retrieval / grounding |
| access_label | Copied/enforced security label from the parent document |
| version | Source document version at ingestion |
| embedding | Vector (e.g. 1024-dim via pgvector) for semantic search |

#### Validation rules (requirements-level)
- `source_id` required and unique in the inventory
- `version`, `effective_date`, `access_label`, `filename` required for ingest
- `access_label` limited to approved values (training manifest: Internal, Restricted)
- checksum must be generated at ingest; reject or flag when file content changes without a controlled update

#### Access filtering
Before vector/text hits are returned or passed to an LLM, filter chunks so only documents the actor may see remain (e.g. exclude Restricted when the actor is not cleared). Exact role↔label mapping is open ([`clarification-log.md`](clarification-log.md)).

#### Citation mapping
Every grounded policy answer must prove: which document (`source_id` / title), which section (`section_name`), which `version`, and that access was allowed. Example shape: “Complaint Escalation Matrix v1.4 — Section: Escalation Timelines”.

#### Index strategy (requirements-level)
- **Vector index:** semantic similarity over chunk text / embeddings
- **Text index:** keyword search over title, section_name (and related fields)
- **Metadata index:** filter/compliance on source_id, version, effective_date, access_label, document_type

**Audit note:** baseline API `audit_event_id` currently aliases `complaint_status_history.status_history_id`. The full product should also append rows to `audit_log` for significant actions.

## 11. Example complaint scenarios
### Scenario A: Payment failed after card replacement
Input summary:
- Customer says a payment failed after receiving a replacement card.
- The complaint states that funds were debited but the merchant was not paid.
- Customer asks for a refund and confirmation that the card replacement caused the issue.

Expected output:
- category: `Card Issue` (Will be given already)
- priority: `Medium`
- facts extracted: card replacement date, payment attempt date, merchant impacted, funds not credited
- evidence: related `transactions` (DEBIT), optional `fee`, prior `service_request` for card replacement; any RAG policy guidance cited with document + version + section
- recommended next step: open `investigation`, review transaction history and card-replacement notes, route to payments operations
- confidence: medium; if ambiguous between Card Issue and Transaction Error, flag manual review

### Scenario B: Access denied to digital banking
Input summary:
- Customer cannot log in after biometric registration failed twice.
- Customer says the digital banking app shows an error and blocks account access.

Expected output:
- category: `Online Banking`
- priority: `Medium` (raise to `High` if Premier segment and prolonged lockout)
- facts extracted: login issue, account access blocked, biometrics failed, customer impact on service access
- evidence: prior Online Banking complaints for the same `customer_id`; relational and/or RAG policy guidance on authentication/access
- if RAG used: citation must include document title, version, and section (e.g. Digital Banking Access Complaint Guide v1.1 — relevant section); Restricted docs excluded unless the actor is authorized
- recommended next step: review authentication logs; create investigation; route to digital operations
- `account_id` may be set if a specific product is implicated

### Scenario C: Fee charged in error
Input summary:
- Customer believes a monthly fee was incorrectly charged after account was migrated.
- Supporting notes mention the account was switched to a new product and a fee was not waived as promised.

Expected output:
- category: `Fee Dispute`
- priority: `Low` or `Medium`
- facts extracted: fee charge date, migration date, prior promise, customer impact
- evidence: matching `fee` row(s) (`reversed = false`), related `transactions`, fee guidance from relational `policy_section` and/or RAG KB
- if RAG used: citation must name document + version + section (e.g. Fee Complaint Guidance v1.2 — relevant section)
- recommended next step: check product rules; recommendation may propose fee reversal for reviewer approval
- if proposed compensation_usd > 1000.00, require approval path before CLOSE

## 12. Prompt and AI task requirements
This system uses AI for structured tasks. Prompt or rule design must support the following tasks. Outputs must use live vocabulary (categories, priorities, statuses) and must not invent columns absent from the schema.

### Task 1: Fact extraction prompt
Input: `customer_narrative`, notes, account metadata, optional `transactions` / `fee`
Output:
- issue summary
- dates involved
- impacted products / accounts
- customer impact
- expected resolution
- risk indicators

Rules:
- extract only evidence-based facts
- do not invent missing facts
- keep output machine-readable

### Task 2: Summary generation prompt
Input: classification, extracted facts, evidence list (including access-filtered RAG chunks), prior case context
Output:
- human-readable summary
- key evidence points with citations (document title + version + section for RAG; transaction ids / prior complaint ids for banking context)
- recommended actions for `recommendation_text`
- escalation triggers

Rules:
- summarise in plain business language
- make the rationale visible
- include confidence or caveats when uncertain
- never ground a policy claim on a chunk the actor was not allowed to access
- never cite only an opaque `chunk_id` without document/section/version

### Task 3: Routing decision prompt (Potentially FALSE)
Input: extracted facts + category + priority + policy context
Output:
- recommended team or queue
- escalation flag
- rationale

Rules:
- use policy-aligned routing logic
- do not create unauthorised compensation or closure decisions
- map escalations to status `ESCALATED` and/or review decision `ESCALATED`

## 13. Acceptance test matrix
The solution passes only if each scenario below produces the expected result.

| Test ID | Scenario | Expected behaviour |
|---|---|---|
| AT-01 | complaint submitted with known `customer_id` | complaint stored; `customer_id` linked; status OPEN |
| AT-02 | complaint with missing account data | `account_id` null; match marked uncertain (CMP023-style) |
| AT-03 | complaint describes a payment/card failure | category `Card Issue` or `Transaction Error`; evidence may include `transactions` |
| AT-04 | complaint describes app login failure | category `Online Banking` |
| AT-05 | complaint is low confidence or ambiguous | flagged for manual review; no auto-route; confidence low |
| AT-06 | analyst/reviewer changes category | updated category and rationale persisted (review decision / audit) |
| AT-07 | complaint has prior related cases / policy evidence | evidence includes historical `complaint` / `service_request` rows and, when RAG is used, access-filtered chunks with `source_id` + section + version |
| AT-08 | case is escalated | status `ESCALATED` (and/or review decision `ESCALATED`); history + audit recorded |
| AT-09 | final decision is made | timestamp, actor, and reasoning stored (`review_decision` and/or close path) |
| AT-10 | summary is generated | readable summary includes next actions and verifiable citations (title, version, section for policy grounding) |
| AT-11 | actor lacks Restricted access | Restricted KB documents/chunks are excluded from retrieval and from LLM context |
| AT-12 | grounded policy answer without provenance | rejected / fails acceptance — must prove document, section, version, and access |

Additional baseline contract checks (already covered by API tests):
- missing/invalid `X-Actor-*` → 401 `UNAUTHENTICATED`
- unknown ids → 404 `NOT_FOUND`
- illegal PATCH transition → 409 `INVALID_TRANSITION`
- wrong role → 403 `FORBIDDEN_ROLE`
- close with compensation_usd > 1000 → 409 `APPROVAL_REQUIRED`

## 14. Risks and assumptions
### Assumptions
- complaint and account data are available in usable form via `complaint_assistant_db`
- the category / priority vocabularies above are the working taxonomy for this training project
- human staff remain in the loop for final action
- policy sections and banking context tables are available for evidence retrieval
- an approved KB manifest / inventory will define which documents RAG may use
- USD is the compensation currency for this project

### Risks
- poor input quality leads to misclassification
- inconsistent narrative style causes extraction gaps
- missing data leads to incorrect customer/account matches
- overreliance on AI recommendations may create business or compliance risk
- unclear ownership between teams may slow case handling
- RAG answers without citations or with broken access filtering create compliance exposure
- Postgres `policy_*` ids and RAG manifest `source_id` values may diverge until owners decide how they relate

## 15. Handoff statement for engineering or AI generation
This specification, together with [`postgres-db-structure-and-seed.sql`](postgres-db-structure-and-seed.sql), [`tasks.md`](tasks.md), [`plan.md`](plan.md), [`clarification-log.md`](clarification-log.md), and the Week 3.2.2 baseline in `src/api/`, is the source of truth for the complaint solution. It includes enough detail for a future AI agent or engineering team to build the entire solution without guessing the product intent.

The system should be designed as a clear workflow:
- intake complaint
- match customer/account context
- classify category and priority
- extract facts
- retrieve evidence (relational + access-filtered RAG chunks with citations)
- generate investigation + recommendation
- allow analyst/reviewer override
- record status history and audit log

If this specification is followed closely, a downstream implementation can produce a complete working solution with data model, prompt logic, RAG provenance, back-end flow, validation tests, and operational review behavior — without renaming live tables or inventing conflicting columns / access matrices.
