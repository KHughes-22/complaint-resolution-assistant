# Metrics Requirements
- Complaint volume by status, category and month.
- - gives us the count of distinct complaints by a specific customer id grouped by month and year
- - we could generate the metrics for all customers based on month and year instead of per customer.
```sql
SELECT complaint_analyst_view.customer_id as customer, COUNT(DISTINCT complaint_analyst_view.complaint_id) AS number_of_complaints, TO_CHAR(complaint_analyst_view.created_at, 'FMMonth YYYY') AS Month_Year
FROM complaint_analyst_view
GROUP BY complaint_analyst_view.customer_id,
TO_CHAR(complaint_analyst_view.created_at, 'FMMonth YYYY');
```

- Open and escalated backlog.
- - returns all of the open and escalated backlog.
- - Didn't know if it wanted the backlog to contain open backlog and an escalated backlog, or a backlog that contains complaints for open and escalated. We could return the count for each of the querries easliy but not specifically asked.
```sql
SELECT complaint_analyst_view.customer_id, rd.decision
FROM complaint_analyst_view
JOIN review_request rr
ON complaint_analyst_view.complaint_id = rr.complaint_id
JOIN review_decision rd
ON rr.review_request_id = rd.review_request_id
WHERE complaint_analyst_view.status = 'OPEN'
AND rd.decision = 'ESCALATED';
```
-- Depending on question we either have open and escalated return or if the complaint is open and is escalated.
```sql
SELECT complaint_analyst_view.customer_id, rd.decision, complaint_analyst_view.status
FROM complaint_analyst_view
LEFT JOIN review_request rr
ON complaint_analyst_view.complaint_id = rr.complaint_id
LEFT JOIN review_decision rd
ON rr.review_request_id = rd.review_request_id
WHERE complaint_analyst_view.status = 'OPEN'
OR rd.decision = 'ESCALATED';
```

- Distinct affected customers.
```sql
SELECT DISTINCT(complaint_analyst_view.customer_id)
FROM complaint_analyst_view
ORDER BY complaint_analyst_view.customer_id ASC
```

- Average closed-case resolution days by category.
- - gets the average amount of days it takes for the investigation to start and then to end based on categories.
- - The dates that it specifically could want could change and all end dates are nullable. here we filter that our complaint status is closed in order for the end date to not be null.
```sql
SELECT c.category, AVG(i.end_date - i.start_date) AS average_investigation_days
FROM complaint_analyst_view v
JOIN complaint c
ON v.complaint_id = c.complaint_id
JOIN investigation i
ON v.investigation_id = i.investigation_id
WHERE c.status = 'CLOSED'
GROUP BY c.category;
```



- Each metric must include a written definition and caveat.
