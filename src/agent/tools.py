from src.api.schemas import (
    AccountList,
    AccountSummary,
    Complaint,
    Customer,
    ServiceRequest,
    StatusHistoryRow,
)
from src.services.complaint_service import ComplaintService
from src.agent.schema import PolicyEvidence
from src.rag.retrieval.retrieval_service import RetrievalService


def get_customer(
    service: ComplaintService,
    customer_id: str,
) -> Customer:
    result = service.get_customer(customer_id)

    return Customer(
        customer_id=result["customer_id"],
        first_name=result["first_name"],
        last_name=result["last_name"],
        segment=result["segment"],
    )


def get_customer_accounts(
    service: ComplaintService,
    customer_id: str,
) -> AccountList:
    result = service.get_accounts(customer_id)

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


def get_complaint(
    service: ComplaintService,
    complaint_id: str,
) -> Complaint:
    result = service.get_complaint(complaint_id)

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

def search_policy(
    retrieval_service: RetrievalService,
    query: str,
    authorized_access_labels: list[str],
    top_k: int = 3,
) -> list[PolicyEvidence]:
    results = retrieval_service.retrieve(
        query=query,
        top_k=top_k,
        authorized_access_labels=authorized_access_labels,
    )

    evidence = []

    for result in results:
        chunk = PolicyEvidence.model_validate(result)

        if chunk.metadata.access_label.value not in authorized_access_labels:
            raise ValueError(
                "Retrieved evidence exceeds the actor's access permissions"
            )

        evidence.append(chunk)

    return evidence