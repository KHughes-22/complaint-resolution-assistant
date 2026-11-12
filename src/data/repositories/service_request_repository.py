from sqlalchemy import text
from sqlalchemy.orm import Session


class ServiceRequestRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_for_customer(self, customer_id: str) -> list[dict]:
        response = self.session.execute(
            text("""
                SELECT request_id, request_type, status, created_date
                FROM service_request
                WHERE customer_id = :customer_id
                ORDER BY created_date, request_id
            """),
            {"customer_id": customer_id},
        )
        result = []
        for row in response.mappings().all():
            result.append(dict(row))
        return result