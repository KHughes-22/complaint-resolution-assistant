from src.data.interfaces.account_repository_interface import AccountRepositoryInterface
from src.schema.account import NewAccount
from sqlalchemy import text
from sqlalchemy.orm import Session

class AccountRepository(AccountRepositoryInterface):
    def __init__(self,session: Session):
        self.session = session

    def get_for_account(self, account_id: str) -> dict | None:
        response = self.session.execute(
            text("""
                SELECT *
                FROM account
                WHERE account_id = :account_id
            """),
            {"account_id": account_id},
        )

        if not response:
            return None
        return dict(response.mappings().first())

    
    def remove_account(self, account_id: str) -> None:
        self.session.execute(
            text("""
                DELETE FROM account
                WHERE account_id = :account_id
            """),
            {"account_id": account_id},
        )

    def add_account(self, account: NewAccount) -> dict | None:
        result = self.session.execute(
            text("""
                INSERT INTO account (
                    account_id,
                    customer_id,
                    account_number,
                    account_type,
                    balance,
                    open_date,
                    status
                )
                VALUES (
                    :account_id,
                    :customer_id,
                    :account_number,
                    :account_type,
                    :balance,
                    :open_date,
                    :status
                )
                RETURNING *
            """),
            account.model_dump(),
        )

        return dict(result.mappings().one())

    def get_by_customer_id(self, customer_id: str) -> list | None:
        response = self.session.execute(
            text("""
                SELECT *
                FROM account
                WHERE customer_id = :customer_id
                ORDER BY account_id
            """),
            {"customer_id": customer_id},
        )
        result = []
        for row in response.mappings().all():
            result.append(dict(row))
        return result


    def update_account(self, account_id: str):
        pass