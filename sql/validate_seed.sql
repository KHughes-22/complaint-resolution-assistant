-- Run after database_schema.sql and the coach's seeddatacrs.sql.
-- Expected: complaint/history = 30 each; every other table = 10.
SELECT 'employee' AS table_name, count(*) AS actual_rows, 10 AS expected_rows FROM public.employee
UNION ALL SELECT 'customer', count(*), 10 FROM public.customer
UNION ALL SELECT 'account', count(*), 10 FROM public.account
UNION ALL SELECT 'complaint', count(*), 30 FROM public.complaint
UNION ALL SELECT 'complaint_status_history', count(*), 30 FROM public.complaint_status_history
UNION ALL SELECT 'transactions', count(*), 10 FROM public.transactions
UNION ALL SELECT 'fee', count(*), 10 FROM public.fee
UNION ALL SELECT 'service_request', count(*), 10 FROM public.service_request
UNION ALL SELECT 'policy_document', count(*), 10 FROM public.policy_document
UNION ALL SELECT 'policy_section', count(*), 10 FROM public.policy_section
UNION ALL SELECT 'investigation', count(*), 10 FROM public.investigation
UNION ALL SELECT 'recommendation', count(*), 10 FROM public.recommendation
UNION ALL SELECT 'review_request', count(*), 10 FROM public.review_request
UNION ALL SELECT 'review_decision', count(*), 10 FROM public.review_decision
UNION ALL SELECT 'customer_response', count(*), 10 FROM public.customer_response
UNION ALL SELECT 'audit_log', count(*), 10 FROM public.audit_log
ORDER BY table_name;

-- Expected: zero rows (incorrect account owners).
SELECT c.complaint_id FROM public.complaint c
JOIN public.account a ON a.account_id = c.account_id
WHERE a.customer_id <> c.customer_id;

-- Expected: three complaints without accounts (valid, not orphans).
SELECT complaint_id FROM public.complaint WHERE account_id IS NULL ORDER BY complaint_id;

-- Expected: zero rows (wrong complaint for recommendation).
SELECT q.review_request_id FROM public.review_request q
JOIN public.recommendation r ON r.recommendation_id = q.recommendation_id
JOIN public.investigation i ON i.investigation_id = r.investigation_id
WHERE q.complaint_id <> i.complaint_id;

-- Seed quality observation: requests with decisions but nonterminal request statuses.
-- These are reported, not automatically rewritten.
SELECT q.review_request_id, q.status AS request_status, d.decision
FROM public.review_request q
JOIN public.review_decision d ON d.review_request_id = q.review_request_id
WHERE q.status IN ('PENDING', 'UNDER_REVIEW')
ORDER BY q.review_request_id;

-- Seed contains no actual decision timestamps or explicit decision actors.
SELECT count(*) AS decisions_missing_explicit_actor FROM public.review_decision WHERE decided_by IS NULL;
