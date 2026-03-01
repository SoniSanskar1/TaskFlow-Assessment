from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class AppError(Exception):
    error: str
    message: str
    details: Dict[str, Any]
    status_code: int

    def to_dict(self) -> Dict[str, Any]:
        return {"error": self.error, "message": self.message, "details": self.details or {}}

    @staticmethod
    def validation_error(message: str, details: Dict[str, Any] | None = None) -> "AppError":
        return AppError("VALIDATION_ERROR", message, details or {}, 400)

    @staticmethod
    def not_found(message: str, details: Dict[str, Any] | None = None) -> "AppError":
        return AppError("NOT_FOUND", message, details or {}, 404)

    @staticmethod
    def invalid_state_transition(message: str, details: Dict[str, Any] | None = None) -> "AppError":
        return AppError("INVALID_STATE_TRANSITION", message, details or {}, 409)

    @staticmethod
    def invariant_violation(message: str, details: Dict[str, Any] | None = None) -> "AppError":
        return AppError("INVARIANT_VIOLATION", message, details or {}, 409)

    @staticmethod
    def conflict(message: str, details: Dict[str, Any] | None = None) -> "AppError":
        return AppError("CONFLICT", message, details or {}, 409)
