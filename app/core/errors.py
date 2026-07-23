from typing import Any


class APIError(Exception):
    def __init__(
        self,
        *,
        code: str,
        message: str,
        status_code: int,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


class NotFoundError(APIError):
    def __init__(self, resource: str, resource_id: object) -> None:
        super().__init__(
            code="not_found",
            message=f"{resource} was not found",
            status_code=404,
            details={"resource": resource, "id": str(resource_id)},
        )


class ConflictError(APIError):
    def __init__(self, message: str, *, details: Any = None) -> None:
        super().__init__(code="conflict", message=message, status_code=409, details=details)


class BusinessRuleError(APIError):
    def __init__(self, message: str, *, details: Any = None) -> None:
        super().__init__(
            code="business_rule_violation", message=message, status_code=422, details=details
        )
