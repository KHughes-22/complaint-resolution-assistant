from abc import ABC, abstractmethod
from typing import List, Optional
from src.schema.account import NewAccount

class AccountRepositoryInterface(ABC):
    @abstractmethod
    def get_for_account(self, account_id: str) -> Optional[dict]:
        pass

    @abstractmethod
    def remove_account(self, account_id: str) -> None:
        pass

    @abstractmethod
    def add_account(self, accounnt: NewAccount) -> str:
        pass

    @abstractmethod
    def update_account(self, account_id: str) -> Optional[dict]:
        pass

    @abstractmethod
    def get_by_customer_id(self, customer_id: str) -> Optional[List]:
        pass



