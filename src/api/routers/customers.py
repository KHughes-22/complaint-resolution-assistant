"""Customer read routes."""

from fastapi import APIRouter, Depends, Path

from src.agent import tools
from src.api.deps import Actor, get_actor, get_service
from src.api.routers.exception_handling import exception_handling
from src.api.schemas import CUSTOMER_ID, AccountList, Customer


router = APIRouter(prefix="/customers", tags=["Read tools"])
CustomerId = Path(pattern=CUSTOMER_ID, examples=["CUS096"])


@router.get(
    "/{customer_id}",
    response_model=Customer,
    operation_id="get_customer",
)
def get_customer_info(
    customer_id: str = CustomerId,
    actor: Actor = Depends(get_actor),
    service=Depends(get_service),
):
    return exception_handling(
        lambda: tools.get_customer(
            service=service,
            customer_id=customer_id,
        ),
        "Get customer",
    )


@router.get(
    "/{customer_id}/accounts",
    response_model=AccountList,
    operation_id="get_accounts",
)
def get_accounts(
    customer_id: str = CustomerId,
    actor: Actor = Depends(get_actor),
    service=Depends(get_service),
):
    return exception_handling(
        lambda: tools.get_customer_accounts(
            service=service,
            customer_id=customer_id,
        ),
        "Get accounts",
    )