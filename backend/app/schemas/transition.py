from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class TaskTransitionRequest(BaseModel):
    version: int = Field(ge=1)
    to_status: Literal["TODO", "IN_PROGRESS", "DONE"]
    reason: str | None = None
