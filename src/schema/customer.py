from pydantic import BaseModel
from datetime import date
from decimal import Decimal

class NewCustomer(BaseModel):
    customer_id:    str
    first_name:     str
    last_name:      str
    email:          str
    phone_number:   str
    segment:        str