from abc import ABC, abstractmethod
from typing import List, Optional
from src.schema.customer import NewCustomer

class CustomerRepositoryInterface(ABC):
    @abstractmethod
    def get_by_id(self, customer_id: str) -> Optional[dict]:
        pass

    @abstractmethod
    def remove_customer(self, customer_id: str) -> None:
        pass

    @abstractmethod
    def add_customer(self, accounnt: NewCustomer) -> str:
        pass

    @abstractmethod
    def update_customer(self, customer_id: str) -> Optional[dict]:
        pass


