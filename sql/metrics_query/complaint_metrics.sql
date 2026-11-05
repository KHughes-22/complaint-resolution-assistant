
SELECT complaint_analyst_view.customer_id as customer, COUNT(DISTINCT complaint_analyst_view.complaint_id) AS number_of_complaints, TO_CHAR(complaint_analyst_view.created_at, 'FMMonth YYYY') AS Month_Year
FROM complaint_analyst_view
GROUP BY complaint_analyst_view.customer_id,
TO_CHAR(complaint_analyst_view.created_at, 'FMMonth YYYY');

SELECT complaint_analyst_view.customer_id, rd.decision
FROM complaint_analyst_view
JOIN review_request rr
ON complaint_analyst_view.complaint_id = rr.complaint_id
JOIN review_decision rd
ON rr.review_request_id = rd.review_request_id
WHERE complaint_analyst_view.status = 'OPEN'
AND rd.decision = 'ESCALATED';

SELECT complaint_analyst_view.customer_id, rd.decision, complaint_analyst_view.status
FROM complaint_analyst_view
LEFT JOIN review_request rr
ON complaint_analyst_view.complaint_id = rr.complaint_id
LEFT JOIN review_decision rd
ON rr.review_request_id = rd.review_request_id
WHERE complaint_analyst_view.status = 'OPEN'
OR rd.decision = 'ESCALATED';

SELECT DISTINCT(complaint_analyst_view.customer_id)
FROM complaint_analyst_view
ORDER BY complaint_analyst_view.customer_id ASC;

SELECT c.category, AVG(i.end_date - i.start_date) AS average_investigation_days
FROM complaint_analyst_view v
JOIN complaint c
ON v.complaint_id = c.complaint_id
JOIN investigation i
ON v.investigation_id = i.investigation_id
WHERE c.status = 'CLOSED'
GROUP BY c.category;