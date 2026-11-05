
SELECT cust.first_name, cust.last_name, c.complaint_id
FROM customer cust
JOIN complaint c
ON cust.customer_id = c.customer_id;


SELECT c.complaint_id, c.customer_narrative, c.account_id, acc.account_type
FROM complaint c
LEFT JOIN account acc
ON c.account_id = acc.account_id;

SELECT 
(
    SELECT COUNT(DISTINCT complaint_id)
    FROM complaint
) AS before_join,
(
    SELECT COUNT(DISTINCT c.complaint_id)
    FROM complaint c
    LEFT JOIN account acc
    ON c.account_id = acc.account_id
) AS after_join;