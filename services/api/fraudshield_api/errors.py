"""Uniform RFC/R03-aligned API error types and response envelopes (R03 §23)."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class FieldError:
    field: str
    message: str


class ApiError(Exception):
    """Domain/transport error serialized cleanly without exposing stack traces or secrets."""

    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        retryable: bool = False,
        field_errors: list[dict[str, str]] | None = None,
        retry_after: int | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.retryable = retryable
        self.field_errors = field_errors or []
        self.retry_after = retry_after
        self.headers = dict(headers or {})

    def to_envelope(self, *, request_id: str) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "request_id": request_id,
            "field_errors": self.field_errors,
            "retryable": self.retryable,
        }


class LockOrderViolationError(RuntimeError):
    """Raised immediately if a writer attempts lock acquisition out of R03 §36 order."""
