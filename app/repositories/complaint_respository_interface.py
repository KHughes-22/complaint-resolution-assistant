from abc import ABC, abstractmethod
from typing import List, Optional
from app.schema.complaint import NewComplaint as Complaint

class ComplaintRepository(ABC):
    @abstractmethod
    def get_by_id(self, compalint_id: str) -> Optional[Complaint]:
        pass
    @abstractmethod
    def add(self, compalint: Complaint) -> None:
        pass
    @abstractmethod
    def list_all(self) -> List[Complaint]:
        pass