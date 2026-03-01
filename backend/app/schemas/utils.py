from __future__ import annotations

from typing import Any, Type, TypeVar

from flask import Request
from pydantic import BaseModel, ValidationError as PydanticValidationError

from app.services.exceptions import AppError

T = TypeVar("T", bound=BaseModel)


def parse_json(request: Request, schema: Type[T]) -> T:
    payload: Any = request.get_json(silent=True)
    if payload is None:
        raise AppError.validation_error("Request body must be valid JSON", details={"body": "missing_or_invalid"})

    try:
        return schema.model_validate(payload)
    except PydanticValidationError as exc:
        raise AppError.validation_error("Payload validation failed", details={"errors": exc.errors()})
