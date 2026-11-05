# Join Query Questions
1. Show each complaint with customer name.
```sql
SELECT cust.first_name, cust.last_name, c.complaint_id
FROM customer cust
JOIN complaint c
ON cust.customer_id = c.customer_id
```
2. Add optional account type without dropping complaints that have no account.
```sql
SELECT c.complaint_id, c.customer_narrative, c.account_id, acc.account_type
FROM complaint c
LEFT JOIN account acc
ON c.account_id = acc.account_id;
```
3. Verify distinct complaint count before and after joins.
```sql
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
```
4. Create complaint_analyst_view containing only justified fields. (could do some more joins depending on infomration wnated)
```sql
CREATE OR REPLACE VIEW complaint_analyst_view AS
SELECT complaint.complaint_id,
complaint.customer_id,
complaint.account_id,
complaint.customer_narrative,
complaint.category,
complaint.priority, 
investigation.analyst_id, 
investigation_id, 
FROM complaint
LEFT JOIN investigation
ON complaint.complaint_id = investigation.complaint_id;
```
