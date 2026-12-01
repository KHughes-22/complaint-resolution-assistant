"""Customer read routes."""

from fastapi import APIRouter, Depends, Path

from src.api.deps import Actor, get_actor, get_service
from src.api.routers.exception_handling import exception_handling
from src.api.schemas import (
    CUSTOMER_ID,
    AccountList,
    AccountSummary,
    Customer,
)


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
    result = exception_handling(
        lambda: service.get_customer(customer_id=customer_id),
        "Get customer",
    )

    return Customer(
        customer_id=result["customer_id"],
        first_name=result["first_name"],
        last_name=result["last_name"],
        segment=result["segment"],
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
    result = exception_handling(
        lambda: service.get_accounts(customer_id=customer_id),
        "Get accounts",
    )

    accounts = []
    for account in result["accounts"]:
        accounts.append(
            AccountSummary(
                account_id=account["account_id"],
                customer_id=account["customer_id"],
                account_type=account["account_type"],
                status=account["status"],
            )
        )

    return AccountList(
        customer_id=result["customer_id"],
        accounts=accounts,
    )