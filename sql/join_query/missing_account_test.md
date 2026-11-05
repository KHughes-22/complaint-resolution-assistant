
1. the account id will always be there in the table.
If we wanted to join the table we would use a left or right join in order to keep the null statments
```sql
SELECT c.account_id, c.complaint_id
FROM complaint c
```
| account_id | complaint_id |
| ---------- | ------------ |
| ACC001     | CMP001       |
| ACC002     | CMP002       |
| ACC003     | CMP003       |
| ACC004     | CMP004       |
| ACC005     | CMP005       |
| ACC006     | CMP006       |
| ACC007     | CMP007       |
| ACC008     | CMP008       |
| ACC009     | CMP009       |
| ACC010     | CMP010       |
| ACC001     | CMP011       |
| ACC001     | CMP012       |
| ACC001     | CMP013       |
| ACC002     | CMP014       |
| ACC002     | CMP015       |
| ACC003     | CMP016       |
| ACC003     | CMP017       |
| ACC003     | CMP018       |
| ACC004     | CMP019       |
| ACC005     | CMP020       |
| ACC005     | CMP021       |
| ACC006     | CMP022       |
| null       | CMP023       |
| ACC007     | CMP024       |
| ACC007     | CMP025       |
| ACC007     | CMP026       |
| ACC008     | CMP027       |
| ACC009     | CMP028       |
| null       | CMP029       |
| null       | CMP030       |