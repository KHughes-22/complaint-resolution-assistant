# Advanced SQL Questions
1. Use CASE for unresolved age buckets 0-7, 8-30 and 31+ days.
- - puts the age of the complaint into three different time buckets
- - arbitrary current date. Used '2025-02-28' to signify current day.
```sql
SELECT v.complaint_id,
CASE 
  WHEN DATE '2025-02-28' - DATE(v.created_at)<=7 THEN '0-7'
  WHEN DATE '2025-02-28' - DATE(v.created_at) <= 30 THEN '8-30'
  ELSE '31+'
END AS age_bucket
FROM complaint_analyst_view v
WHERE v.status <> 'CLOSED'
```

2. Use a CTE to identify repeat complainants.
- - creates a CTE for repeat complaints.
- - abiguity can be from what is a repeat complaint.
- - I think it would be a duplicate complaint where customer id, account id and customer narrative are all the exact same.
- - In this case we would have 0 dupliacte complaints. We are checking for all complaints if it has a duplicate by using Count(*) > 1
```sql
WITH repeat_complaints AS(
    SELECT c.customer_id, c.account_id, c.customer_narrative
    FROM complaint c
    GROUP BY c.customer_id, c.account_id, c.customer_narrative
    HAVING COUNT(*) > 1
    ORDER BY c.customer_id ASC
)
SELECT *
FROM repeat_complaints
```
3. Use ROW_NUMBER to select latest status per complaint.
-- my changed_at was timestamped default (current time)by injection. and might need to looked into more. so all timestamps are the same
```sql
SELECT *, ROW_NUMBER() OVER (ORDER BY csh.changed_at ASC)
FROM complaint_status_history csh
LIMIT 1
```
4. Rank customers by complaint count.
- - ranks the customer by the amount of complaints they have.
```sql
SELECT ROW_NUMBER() OVER (ORDER BY COUNT(DISTINCT complaint_id) DESC), customer_id, COUNT(DISTINCT complaint_id) as number_of_complaints
FROM complaint_analyst_view
GROUP BY customer_id;
```
