# Basic Query Questions
1. List all open complaints.
```sql
SELECT *
FROM complaint c
WHERE c.status = 'OPEN';
```

2. List high-priority unresolved complaints.
```sql
SELECT *
FROM complaint c
WHERE c.priority = 'High'
AND c.status <> 'CLOSED';
```

3. Count complaints by status.
```sql
SELECT c.status, COUNT(*) as complaint_status_number
FROM complaint c
GROUP BY status;
```

4. Count complaints by category.
```sql
SELECT c.category, COUNT(*) as category_count
FROM complaint c
GROUP BY c.category;
```

5. Show complaints for a supplied customer ID.
```sql
SELECT c.customer_id, c.customer_narrative
FROM complaint c
WHERE c.customer_id = 'CUS001';
```

6. Show complaints opened within a supplied date range.
```sql
SELECT *
FROM complaint c
WHERE c.created_at BETWEEN '2025-01-01 09:00:00+00' AND '2025-01-24 16:30:00+00';
```

7. List closed complaints where date_closed is missing (expected zero).
```sql
SELECT c.*
FROM investigation i
JOIN complaint c
ON i.complaint_id = c.complaint_id
WHERE c.complaint_status IS 'CLOSED'
AND i.end_date IS NULL;
```

8. Show the ten most recently opened complaints.
```sql
SELECT *
FROM complaint c
ORDER BY c.created_at DESC
LIMIT 10;
```
