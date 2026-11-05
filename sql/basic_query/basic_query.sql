
SELECT *
FROM complaint c
WHERE c.status = 'OPEN';

SELECT *
FROM complaint c
WHERE c.priority = 'High'
AND c.status <> 'CLOSED';

SELECT c.status, COUNT(*) as complaint_status_number
FROM complaint c
GROUP BY status;

SELECT c.category, COUNT(*) as category_count
FROM complaint c
GROUP BY c.category;

SELECT c.customer_id, c.customer_narrative
FROM complaint c
WHERE c.customer_id = 'CUS001';

SELECT *
FROM complaint c
WHERE c.created_at BETWEEN '2025-01-01 09:00:00+00' AND '2025-01-24 16:30:00+00';

SELECT c.*
FROM investigation i
JOIN complaint c
ON i.complaint_id = c.complaint_id
WHERE c.complaint_status IS 'CLOSED'
AND i.end_date IS NULL;


SELECT *
FROM complaint c
ORDER BY c.created_at DESC
LIMIT 10;