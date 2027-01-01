from pydantic import BaseModel
from datetime import date
from decimal import Decimal

class NewAccount(BaseModel):
    account_id:     str
    customer_id:    str
    account_number: str
    account_type:   str
    status:         str
    balance:        Decimal
    open_date:      date