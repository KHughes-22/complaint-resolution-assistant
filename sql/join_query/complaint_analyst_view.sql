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