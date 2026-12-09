import logging
from fastapi import APIRouter, Depends, Path 
from src.api.deps import Actor, get_actor, get_service 
from src.api.schemas import (COMPLAINT_ID, CloseComplaintRequest, CloseComplaintResult, Complaint, 
StatusUpdateRequest, StatusUpdateResult, ComplaintSummary,
ServiceRequest, StatusHistoryRow) 
from src.api.routers.exception_handling import exception_handling

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/complaints") 

ComplaintId = Path(pattern=COMPLAINT_ID, examples=["CMP001"]) 


@router.get(
    "/{complaint_id}",
    response_model=Complaint,
    operation_id="get_complaint",
)
def get_complaint(
    complaint_id: str = ComplaintId,
    actor: Actor = Depends(get_actor),
    service=Depends(get_service),
):
    result = exception_handling(
        lambda: service.get_complaint(complaint_id=complaint_id),
        "Get complaint",
    )

    history = []
    for row in result["history"]:
        history.append(
            StatusHistoryRow(
                status_history_id=row["status_history_id"],
                new_status=row["new_status"],
                comments=row["comments"],
            )
        )

    requests = []
    for row in result["linked_service_requests"]:
        requests.append(
            ServiceRequest(
                request_id=row["request_id"],
                request_type=row["request_type"],
                status=row["status"],
            )
        )

    return Complaint(
        complaint_id=result["complaint_id"],
        customer_id=result["customer_id"],
        category=result["category"],
        customer_narrative=result["customer_narrative"],
        status=result["status"],
        history=history,
        linked_service_requests=requests,
    )


@router.get("",response_model=list[ComplaintSummary], operation_id="get_all_complaints",)
def get_all_complaints(actor: Actor = Depends(get_actor), service = Depends(get_service)):
    return exception_handling(lambda: service.get_all_complaints(), "Complaints")


@router.patch("/{complaint_id}/status", response_model=StatusUpdateResult,
               operation_id = "update_complaint_status")
def update_complaint_status(complaint_id: str, new_status: StatusUpdateRequest,
                            actor: Actor = Depends(get_actor), service = Depends(get_service)):
    return exception_handling(
        lambda:
        service.change_status(
        complaint_id,
        new_status.target_status,
        new_status.reason,
        role = actor.role,
        actor_id = actor.actor_id
        ), "Update Compliant"
    )

@router.post("/{complaint_id}/close", response_model= CloseComplaintResult, operation_id="close_complaint")
def close_complaint(complaint_id: str, close_complaint: CloseComplaintRequest,
                     actor: Actor = Depends(get_actor), service = Depends(get_service)):

    return exception_handling(
        lambda: service.close(
        complaint_id,
        close_complaint = close_complaint,
        compensation_usd = close_complaint.resolution.compensation_usd,
        role = actor.role,
        actor_id = actor.actor_id,
        reason = close_complaint.reason,
        ),
        "Close_complaint"
    )
