from fastapi import APIRouter, Depends, Path 
from src.api.deps import Actor, get_actor, get_service 
from src.api.schemas import (COMPLAINT_ID, CloseComplaintRequest, CloseComplaintResult, Complaint, 
StatusUpdateRequest, StatusUpdateResult) 

router = APIRouter(prefix="/complaints") 

  

ComplaintId = Path(pattern=COMPLAINT_ID, examples=["CP00057"]) 


@router.get("/{complaint_id}", response_model=Complaint, operation_id="get_complaint")
def get_complaint(complaint_id: str =  ComplaintId, actor: Actor = Depends(get_actor),
                  service = Depends(get_service)):
    return service.get_complaint(complaint_id)

@router.patch("/{complaint_id}/status", response_model=StatusUpdateResult,
               operation_id = "update_complaint_status")
def update_complaint_status(complaint_id: str, new_status: StatusUpdateRequest,
                            actor: Actor = Depends(get_actor), service = Depends(get_service)):
    return service.change_status(
        complaint_id,
        new_status.target_status,
        new_status.reason,
        role = actor.role,
        actor_id = actor.actor_id
    )

@router.post("/{complaint_id}/close", response_model= CloseComplaintRequest, operation_id="close_complaint")
def close_complaint(complaint_id: str, close_complaint: CloseComplaintRequest,
                     actor: Actor = Depends(get_actor), service = Depends(get_service)):
    return service.close(
        complaint_id,
        close_complaint = close_complaint.resolution.compensation_usd,
        role = actor.role,
        actor_id = actor.actor_id,
        reason = close_complaint.reason,

    )
