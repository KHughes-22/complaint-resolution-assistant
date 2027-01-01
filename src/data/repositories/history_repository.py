from sqlalchemy import text
from sqlalchemy.orm import Session

from src.data.interfaces.history_repository_interface import HistoryRepositoryInterface
from src.schema.history import History


class HistoryRepository(HistoryRepositoryInterface):
    def __init__(self, session: Session):
        self.session = session

    def get_for_complaint(self, complaint_id: str) -> list[dict]:
        response = self.session.execute(
            text("""
                SELECT *
                FROM complaint_status_history
                WHERE complaint_id = :complaint_id
                ORDER BY status_timestamp, status_history_id
            """),
            {"complaint_id": complaint_id},
        )
        dict_response = []
        for row in response.mappings().all():
            dict_response.append(dict(row))

        return dict_response

    def next_id(self) -> int:
        result = self.session.execute(
            text("""
                SELECT COALESCE(MAX(status_history_id), 0) + 1
                FROM complaint_status_history
            """)
        )

        return result.scalar_one()

    def add(self, history: History) -> int:
        result = self.session.execute(
            text("""
                INSERT INTO complaint_status_history (
                    status_history_id,
                    complaint_id,
                    old_status,
                    new_status,
                    changed_by,
                    comments,
                    status_timestamp
                )
                VALUES (
                    :status_history_id,
                    :complaint_id,
                    :old_status,
                    :new_status,
                    :changed_by,
                    :comments,
                    :status_timestamp
                )
                RETURNING status_history_id
            """),
            history.model_dump(),
        )

        return result.scalar_one()