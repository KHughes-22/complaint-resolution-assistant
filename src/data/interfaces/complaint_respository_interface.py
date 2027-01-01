from abc import ABC, abstractmethod
from typing import List, Optional
from src.schema.complaint import NewComplaint as Complaint

class ComplaintRepositoryInterface(ABC):
    @abstractmethod
    def get_by_id(self, compalint_id: str) -> Optional[dict]:
        pass
    @abstractmethod 
    def get_all_complaints(self) -> list[dict]:
        pass
    @abstractmethod
    def add(self, compalint: Complaint) -> None:
        pass
    @abstractmethod
    def list_all(self) -> List[Complaint]:
        pass
    @abstractmethod
    def update_status(self, compalint_id: str, status: str) -> int:
        pass