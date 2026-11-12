from datetime import datetime
from pydantic import BaseModel


class History(BaseModel):
    status_history_id: int
    complaint_id: str
    old_status: str | None = None
    new_status: str
    changed_by: str
    comments: str
    status_timestamp: datetime