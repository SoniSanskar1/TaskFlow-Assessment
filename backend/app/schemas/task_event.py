from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TaskEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    from_status: str
    to_status: str
    reason: str | None
    created_at: datetime
