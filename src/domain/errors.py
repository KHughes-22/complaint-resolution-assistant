"""Domain errors (Exercise 3.1.2). The service raises these; the API turns each
one into the contract error envelope (Exercise 3.3.2). Each carries its contract code."""


class DomainError(Exception):
    code = "DOMAIN_ERROR"
    http_status = 400
    retryable = False

    def __init__(self, message, details=None):
        super().__init__(message)
        self.message = message
        self.details = details or []


class NotFound(DomainError):
    code, http_status = "NOT_FOUND", 404


class ForbiddenRole(DomainError):
    code, http_status = "FORBIDDEN_ROLE", 403


class InvalidTransition(DomainError):
    code, http_status = "INVALID_TRANSITION", 409


class ApprovalRequired(DomainError):
    code, http_status = "APPROVAL_REQUIRED", 409