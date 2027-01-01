"""The exact action reviewed by the human and passed to the Write agent."""
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.api.schemas import COMPLAINT_ID
from src.domain.models import ComplaintStatus


class WriteAction(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    action: Literal["update_status", "close"]
    complaint_id: str = Field(pattern=COMPLAINT_ID)
    reason: str = Field(min_length=5, max_length=500)
    target_status: ComplaintStatus | None = None
    compensation_usd: Decimal = Field(default=Decimal("0"), ge=0)

    @model_validator(mode="after")
    def check_action_fields(self):
        if self.action == "update_status":
            if self.target_status is None:
                raise ValueError("A status update requires target_status")
            if self.target_status == ComplaintStatus.CLOSED:
                raise ValueError("Use action=close for complaint closure")
            if self.compensation_usd != 0:
                raise ValueError("Compensation belongs to a closure, not a status update")
        elif self.target_status not in {None, ComplaintStatus.CLOSED}:
            raise ValueError("A closure cannot specify a different target status")
        return self

    def mcp_arguments(self) -> dict:
        if self.action == "update_status":
            return {
                "complaint_id": self.complaint_id,
                "target_status": self.target_status.value,
                "reason": self.reason,
            }
        return {
            "complaint_id": self.complaint_id,
            "reason": self.reason,
            "compensation_usd": str(self.compensation_usd),
        }
