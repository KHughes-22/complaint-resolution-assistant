from app.respositories.complaint_repository import ComplaintRepository
from app.schema.complaint import NewComplaint

class ComplaintServices:
    def __init__(self, repository: ComplaintRepository):
        self.repository = repository

    def get_complaint(self, complaint_id: str):
        return self.repository.get_by_id(complaint_id)

    def get_customer_complaints(self, customer_id: str):
        return self.repository.list_by_customer(customer_id)