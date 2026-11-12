from src.data.repositories.history_repository import HistoryRepository

class HistoryServices:
    def __init__(self, repository: HistoryRepository):
        self.repository = repository

    def get_for_complaint(self,complaint_id: str):
        pass