from sqlalchemy import text
from sqlalchemy.orm import Session

from src.data.interfaces.customer_repository_interface import CustomerRepositoryInterface
from src.schema.customer import NewCustomer


class CustomerRepository(CustomerRepositoryInterface):
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, customer_id: str) -> dict | None:
        result = self.session.execute(
            text("""
                SELECT *
                FROM customer
                WHERE customer_id = :customer_id
            """),
            {"customer_id": customer_id},
        )

        response = result.mappings().first()

        if response is None:
            return None

        return dict(response)

    def remove_customer(self, customer_id: str) -> None:
        self.session.execute(
            text("""
                DELETE FROM customer
                WHERE customer_id = :customer_id
            """),
            {"customer_id": customer_id},
        )

    def add_customer(self, customer: NewCustomer) -> dict:
        raise NotImplementedError(
            "Insert query needs to be implemented using NewCustomer's fields."
        )

    def update_customer(self, customer_id: str):
        raise NotImplementedError("Customer update is not implemented.")