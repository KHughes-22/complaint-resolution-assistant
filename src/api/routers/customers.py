"""T-001 and T-002 (Exercise 3.2.2).""" 

from fastapi import APIRouter, Depends, Path 
from src.api.deps import Actor, get_actor, get_service 
from src.api.schemas import CUSTOMER_ID, AccountList, Customer 
from src.api.routers.exception_handling import exception_handling
  

router = APIRouter(prefix="/customers", tags=["Read tools"]) 
CustomerId = Path(pattern=CUSTOMER_ID, examples=["CUS096"]) 


@router.get("/{customer_id}", response_model=Customer, operation_id="get_customer", status_code=200)
def get_customer_info(customer_id: str = CustomerId, actor: Actor = Depends(get_actor), 
                 service=Depends(get_service)): 
        return exception_handling(
        lambda: service.get_customer(customer_id), "get customer")

@router.get("/{customer_id}/accounts", response_model=AccountList, operation_id="get_accounts") 
def get_accounts(customer_id: str = CustomerId, actor: Actor = Depends(get_actor), 
                 service=Depends(get_service)): 
      result =  exception_handling(
          lambda:service.get_accounts(customer_id),"get_accounts")

      accounts = []
      for account in result["accounts"]:
                     accounts.append({
            "account_id": account["account_id"],
            "customer_id": account["customer_id"],
            "account_type": account["account_type"],
            "status": account["status"],
        })

      return {
        "customer_id": result["customer_id"],
        "accounts": accounts,
      }