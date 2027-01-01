from abc import ABC, abstractmethod
from typing import List, Optional

class HistoryRepositoryInterface(ABC):
    @abstractmethod
    def get_for_complaint(self, complaint_id: str) -> Optional[dict]:
        pass

    @abstractmethod
    def next_id(self) -> int:
        pass

    @abstractmethod
    def add(complaint_id: str, old_status: str, new_status: str, changed_at, changed_by_rol: str) -> str:
        pass
