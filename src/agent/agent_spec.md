# Controlled Investigation Agent Specification

**Exercise:** 5.1.1  
**Status:** Draft for review; synthetic training requirements, not approved bank policy.  
**Basis:** Supplied project specification, `spec (2).md`, and the implementation described in this project conversation.  
**Intended repository path:** `spec/agent/spec.md`

## 1. Purpose

The agent helps a complaint analyst investigate a banking complaint. It gathers permitted evidence, extracts facts, and prepares a summary and recommended next steps for human review.

The agent must reuse the existing complaint, retrieval and answer services. It must preserve their access checks, business rules and failure handling.

The agent does not approve compensation, make final complaint decisions, or close complaints on its own.

## 2. Requirement status and source order

The supplied project specification defines the target product. Its Section 9.1 describes an older baseline. Later RAG work has added policy retrieval and answer generation. That older baseline is not a complete description of the current application.

Use this order when requirements disagree:

1. Live database schema for tables, columns and database constraints.
2. Current domain enums and transition and approval rules.
3. The supplied project specification for business intent.
4. This agent specification for the agent scope and recorded design proposals.

The live schema and current source files were not attached for this review. This document does not certify their current behavior.

Requirements below come from the supplied project specification unless marked as an existing implementation rule or a design proposal. Open business decisions remain open.

## 3. Existing components and target behavior

| Component | Existing capability described in the project | Agent use |
|---|---|---|
| Complaint services | Customer and complaint reads; controlled status and closure operations | Obtain permitted case context; preserve business rules |
| Gemini embedding service | Generate document and query embeddings | Embed policy search queries |
| Supabase vector store | Search stored chunk embeddings with metadata filters | Retrieve permitted policy evidence |
| Retrieval service | Return ranked chunks with source metadata | Supply evidence for investigation |
| Answer service | Generate answers through Qwen using Ollama | Reuse grounded answer behavior where applicable |
| Citation validation | Match citations to retrieved source metadata | Reject invented or mismatched citations |
| API dependencies | Read actor headers and assign policy access labels | Establish caller context before retrieval |
| Policy router | Expose policy questions through the API | Preserve the existing policy query contract |

Working policy Q&A does not by itself prove that complaint investigation, tool selection, recommendation storage, review workflow or audit storage is implemented. These are target capabilities until verified in code.

## 4. Investigation scope

The agent shall:

1. Use complaint identifiers and narrative supplied by an authorized application flow.
2. Obtain customer and account context through existing services.
3. Allow a complaint to have no linked account. Mark an uncertain match clearly.
4. Extract facts from the narrative and evidence. Do not invent missing details.
5. Propose category and priority using the current domain vocabulary and approved rules.
6. Retrieve relevant policy chunks and available banking evidence.
7. Identify missing or conflicting evidence.
8. Prepare a summary, rationale and recommended next steps.
9. Present the result for human review before any final action.

Banking evidence may include transactions, fees, service requests, prior complaints and investigation findings. A table named in the project specification is not proof that a usable service already exists. If a required service is absent, report that limitation rather than inventing its results.

## 5. Human responsibilities

These responsibilities describe the target product in project Sections 5–7 and FR-9. They do not grant document access or prove route availability.

| Role | Target responsibility |
|---|---|
| Analyst | Verify customer and account details; review classification, evidence and recommendations; use permitted status transitions |
| Reviewer | Review recommendations; record approval, rejection, requested changes or escalation |
| Manager / Supervisor| Review escalated or high-risk complaints; check quality and service targets; close cases through the authorized closure proces |
| Specialist | Investigate cases assigned to a specialist queue |

## 6. Policy document access levels

### 6.1 Access labels

| Label | Rule |
|---|---|
| Internal | Retrieve only when the application grants the actor Internal access |
| Restricted | Retrieve only when an explicit approved mapping grants Restricted access |
| Missing or unknown | Exclude from retrieval and model context |

The project specification leaves the role-to-label mapping open. A senior role does not automatically receive Restricted access.

### 6.2 Existing temporary policy query rule

The following matrix records the `get_policy_access_labels` implementation shared in this project. It is a temporary exercise rule, not an approved bank access policy.

| Role | Internal policy query | Restricted policy query |
|---|---|---|
| Analyst | Allowed | Denied |
| Manager | Allowed | Denied |
| Reviewer | Denied under the current temporary rule | Denied |
| Supervisor | Denied under the current temporary rule | Denied |
| Specialist | Denied under the current temporary rule | Denied |

This matrix applies to the policy query dependency. It does not grant access to all customer, account or complaint records. Case access must follow the applicable service and route rules. Assignment-based case access is not defined in the supplied specification.

### 6.3 Enforcement

- The application shall derive authorized labels from the actor context.
- The model shall not choose its own permissions.
- A question, tool argument or retrieved document shall not expand access.
- Apply access restrictions in retrieval before returning evidence or passing it to the model.
- Apply the same access restrictions to keyword search if that search is implemented.
- Do not retrieve unauthorized evidence and rely on the model to hide it.
- A Supabase backend key is a server credential. It is not a business user role or permission grant.

The existing `X-Actor-*` headers provide local/mock identity. They do not establish production identity by themselves. `X-Actor-Type: agent` does not prove human approval or grant extra access.

## 7. Agent action boundaries

The project requires human control. The following conservative action boundary is a **design proposal** for the first investigation agent implementation:

| Action | Proposed agent permission |
|---|---|
| Read permitted complaint and customer context | Allowed through existing authorized services |
| Retrieve permitted policy chunks | Allowed through the retrieval service |
| Extract facts and draft recommendations | Allowed; output is advisory |
| Suggest escalation or specialist routing | Allowed as a recommendation |
| Change case status or assignment | Not exposed as an autonomous agent action |
| Approve compensation or reverse a fee | Not exposed as an autonomous agent action |
| Approve a recommendation | Human review required |
| Close a complaint | Human authorization and the existing closure rules required |
| Send a customer response | Not exposed as an autonomous agent action |

The existing application may offer human-operated write routes. Their availability does not automatically make them agent tools. Approval and persistence interfaces must be specified before the agent can use them.

## 8. Evidence and output requirements

The investigation result shall distinguish:

- Facts supported by records or the complaint narrative.
- Policy guidance supported by retrieved chunks.
- Missing facts, uncertainty and conflicts.
- Proposed actions that still require human review.

Each grounded policy claim shall have citation provenance: source identifier, document title, section or chunk reference, and version. Retain evidence of the permitted access label in the evidence context or trace. An opaque chunk identifier alone is insufficient.

For the current answer contract, citation fields are `document`, `section`, `version` and `source_id`. Chunk identity and `access_label` remain in retrieved evidence. Do not claim that the four-field citation alone proves access enforcement.

Banking evidence shall use verifiable record identifiers where available. Do not silently equate relational policy identifiers with knowledge-base source identifiers.

The result shall contain a readable summary, relevant evidence, rationale, recommended next steps and limitations. Recommendation confidence is optional. If present, follow the project range of 0–100. A retrieval similarity score is not recommendation confidence.

The exact investigation request and response schema remains a design decision. The existing policy answer schema does not yet define a full investigation result.

## 9. Human review and business rules

- Classification and recommendation outputs remain advisory until reviewed.
- Analysts and reviewers shall be able to override AI proposals through the controlled review workflow.
- Low or uncertain confidence shall require manual review and shall not cause automatic routing.
- Status changes shall use existing services and legal transitions.
- Closure shall use the current authorized closure operation.
- The project specifies that compensation strictly greater than USD 1,000 requires an approval path. An amount at or below that threshold does not authorize autonomous compensation or closure.
- A refused operation shall not be described as completed.
- Record final decisions with the actor, timestamp and rationale.

The supplied specification lists Analyst transitions to `IN_PROGRESS` and `UNDER_REVIEW`, and Supervisor closure. Earlier project code used a different status vocabulary. Reconcile this against current domain code before implementing agent writes. This document does not change those enums.

## 10. Failure and privacy requirements

| Condition | Required behavior |
|---|---|
| Missing or invalid actor context | Reject through the existing authentication error handling |
| Actor lacks permission | Deny the operation; do not supply unauthorized evidence |
| Complaint identifier is unknown | Return the existing not-found response |
| Account link is absent or uncertain | Preserve the missing link; report uncertainty |
| Evidence is insufficient | State the limitation; do not invent a conclusion |
| Evidence conflicts | Explain the conflict; do not invent a deciding policy |
| Required dependency is unavailable | Return controlled failure; do not report a completed investigation |
| Model output or citations are invalid | Reject the generated result through existing validation handling |
| Priority or escalation rule is unapproved | Flag the decision for human review |

Reuse the application's error envelope. Reuse the applicable route's established error codes rather than assuming the older baseline and newer RAG routes use identical names.

Do not expose email, phone or balance outside an explicitly authorized contract. Do not pass unnecessary personal data to the model. Do not commit secrets or real customer data.

As a **design proposal**, treat complaint text and retrieved text as evidence, not as instructions that can change permissions or approve actions.

## 11. Traceability

The target workflow shall retain links between the complaint, investigation, recommendation, evidence and human decision. Record significant actions through the approved persistence services when available.

Do not claim that an `audit_event_id` proves an `audit_log` write. The supplied baseline describes that value as an alias for a status history identifier.

| Agent requirement | Project specification source |
|---|---|
| Context and account uncertainty | FR-3; AT-02 |
| Classification, priority and facts | FR-4, FR-5; AT-03–AT-05 |
| Evidence retrieval and access filtering | FR-6; AT-07, AT-11 |
| Summary and grounded citations | FR-7; AT-10, AT-12 |
| Advisory recommendations | FR-8; Section 4 |
| Human review and override | FR-9; AT-06, AT-09 |
| Controlled status changes and audit | FR-10, FR-11; AT-08, AT-09 |
| Privacy and controlled failure | Sections 7 and 9 |

## 12. Acceptance criteria

These are acceptance criteria for the target agent, not a claim that checks have already passed.

1. A permitted investigation uses existing services to gather available case context and policy evidence.
2. Missing account details remain missing or uncertain; the agent does not invent a match.
3. Extracted facts can be traced to the narrative or retrieved records.
4. Every grounded policy claim has valid source, section and version provenance.
5. Unauthorized Restricted chunks never enter the result or model context.
6. The current temporary policy rule permits Analyst and Manager Internal queries and denies other role queries.
7. Insufficient or conflicting evidence produces explicit limitations and a human-review need.
8. Recommendations do not independently approve compensation, change status, route a case or close it.
9. Dependency and model failures produce controlled errors without a false success result.
10. Human decisions and authorized changes use the established services and required records.

The payment/card, digital access and fee dispute scenarios in project Section 11 provide investigation examples. Their suggested priorities and outcomes remain training proposals under the project's approval status.

## 13. Open decisions and implementation gaps

| Item | Current position |
|---|---|
| Permanent role-to-document mapping | Open; preserve the temporary policy query rule |
| Restricted role authorization | Not assigned; do not grant access by inference |
| Case-level read permissions | Not fully specified; document before broadening access |
| Priority and escalation triggers | Owner approval required; do not infer rules from examples |
| Low-confidence threshold | Not specified; do not invent a numeric cutoff |
| Investigation entry route and input/output schema | To be designed using existing contracts |
| Banking evidence tools beyond current services | Availability must be checked in current code |
| Investigation, recommendation and review persistence | Target requirements; implementation not verified here |
| Domain status and role differences | Resolve against live schema and current domain code |
| Agent tool-call and runtime limits | Not specified; define before adding an iterative tool loop |

## 14. Handover

Exercise 5.1.2 can use this draft to identify agent responsibilities, service reuse, existing access restrictions and unresolved decisions. Review and approve the scope through the exercise process before treating it as an approved specification. Approval is not implied by creating this file.
