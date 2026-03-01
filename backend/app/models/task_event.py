from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class TaskEvent(Base):
    __tablename__ = "task_events"

    __table_args__ = (
        CheckConstraint("from_status IN ('TODO','IN_PROGRESS','DONE')", name="ck_task_events_from_status"),
        CheckConstraint("to_status IN ('TODO','IN_PROGRESS','DONE')", name="ck_task_events_to_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)

    from_status: Mapped[str] = mapped_column(String(20), nullable=False)
    to_status: Mapped[str] = mapped_column(String(20), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    task = relationship("Task", back_populates="events")
