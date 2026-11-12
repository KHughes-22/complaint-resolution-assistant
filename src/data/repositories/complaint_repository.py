from datetime import date

from sqlalchemy import text
from sqlalchemy.orm import Session
from src.data.interfaces.complaint_respository_interface import ComplaintRepositoryInterface
from src.schema.complaint import NewComplaint

class ComplaintRepository(ComplaintRepositoryInterface):
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, complaint_id: str) -> dict | None:
        response = self.session.execute(
            text("""
                SELECT *
                FROM complaint
                WHERE complaint_id = :complaint_id
            """),
            {"complaint_id": complaint_id},
        )

        row = response.mappings().first()
        if not row:
            return None
        
        return dict(row)

    def list_all(self, customer_id: str) -> list[dict]:
        response = self.session.execute(
            text("""
                SELECT *
                FROM complaint
                WHERE customer_id = :customer_id
                ORDER BY complaint_id
            """),
            {"customer_id": customer_id},
        )
        result = []
        for row in response.mappings().all():
            result.append(dict(row))
        return result

    def update_status(self,complaint_id: str,status: str,date_closed: date | None = None,) -> int:
        response = self.session.execute(
            text("""
                UPDATE complaint
                SET status = :status,
                    date_closed = :date_closed
                WHERE complaint_id = :complaint_id
            """),
            {
                "complaint_id": complaint_id,
                "status": status,
                "date_closed": date_closed,
            },
        )

        return response.rowcount

    def add(self, complaint: NewComplaint) -> dict:
        raise NotImplementedError("Complaint creation is not implemented yet.")