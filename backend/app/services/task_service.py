from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.domain.workflow import Status, can_transition, is_rollback_transition
from app.models import Project, Task, TaskEvent
from app.schemas.task import TaskCreate, TaskUpdate
from app.schemas.transition import TaskTransitionRequest
from app.services.exceptions import AppError


class TaskService:
    @staticmethod
    def list_tasks_for_project(session: Session, project_id: int) -> list[Task]:
        # Ensure project exists
        if session.get(Project, project_id) is None:
            raise AppError.not_found("Project not found", details={"project_id": project_id})

        return list(
            session.scalars(
                select(Task).where(Task.project_id == project_id).order_by(Task.created_at.desc())
            ).all()
        )

    @staticmethod
    def create_task(session: Session, project_id: int, payload: TaskCreate) -> Task:
        if session.get(Project, project_id) is None:
            raise AppError.not_found("Project not found", details={"project_id": project_id})

        task = Task(
            project_id=project_id,
            title=payload.title,
            description=payload.description,
            priority=payload.priority,
            status=Status.TODO.value,
        )
        session.add(task)
        session.flush()
        return task

    @staticmethod
    def get_task(session: Session, task_id: int) -> Task:
        task = session.get(Task, task_id, populate_existing=True)
        if not task:
            raise AppError.not_found("Task not found", details={"task_id": task_id})
        return task

    @staticmethod
    def update_task(session: Session, task_id: int, payload: TaskUpdate) -> Task:
        logger = logging.getLogger(__name__)
        TaskService.get_task(session, task_id)  # 404 if missing

        values = {"updated_at": datetime.utcnow(), "version": Task.version + 1}
        fields = payload.model_fields_set

        if "title" in fields and payload.title is not None:
            values["title"] = payload.title
        if "description" in fields:
            values["description"] = payload.description
        if "priority" in fields and payload.priority is not None:
            values["priority"] = payload.priority

        result = session.execute(
            update(Task)
            .where(Task.id == task_id, Task.version == payload.version)
            .values(**values)
            .execution_options(synchronize_session=False)
        )
        if result.rowcount != 1:
            logger.warning(
                "task.update.conflict",
                extra={
                    "error_code": "CONFLICT",
                    "details": {"task_id": task_id, "expected_version": payload.version},
                },
            )
            raise AppError.conflict(
                "Task was updated by another request (version mismatch)",
                details={"task_id": task_id, "expected_version": payload.version},
            )

        return TaskService.get_task(session, task_id)

    @staticmethod
    def delete_task(session: Session, task_id: int) -> None:
        TaskService.get_task(session, task_id)
        session.execute(delete(Task).where(Task.id == task_id))

    @staticmethod
    def transition_task(session: Session, task_id: int, payload: TaskTransitionRequest) -> Task:
        logger = logging.getLogger(__name__)
        task = TaskService.get_task(session, task_id)

        try:
            from_status = Status(task.status)
        except ValueError:
            # Should be impossible with DB constraint, but keep service defensive.
            logger.warning(
                "task.invariant_violation",
                extra={
                    "error_code": "INVARIANT_VIOLATION",
                    "details": {"task_id": task_id, "status": task.status},
                },
            )
            raise AppError.invariant_violation(
                "Task status in database is invalid",
                details={"task_id": task_id, "status": task.status},
            )

        to_status = Status(payload.to_status)

        logger.info(
            "task.transition.attempt",
            extra={
                "details": {
                    "task_id": task_id,
                    "from_status": from_status.value,
                    "to_status": to_status.value,
                    "expected_version": payload.version,
                }
            },
        )

        if not can_transition(from_status, to_status):
            logger.warning(
                "task.transition.invalid",
                extra={
                    "error_code": "INVALID_STATE_TRANSITION",
                    "details": {
                        "task_id": task_id,
                        "from_status": from_status.value,
                        "to_status": to_status.value,
                    },
                },
            )
            raise AppError.invalid_state_transition(
                f"Transition {from_status.value} -> {to_status.value} is not allowed",
                details={"task_id": task_id, "from_status": from_status.value, "to_status": to_status.value},
            )

        # Rollbacks require a reason for auditability.
        if is_rollback_transition(from_status, to_status) and (payload.reason is None or payload.reason.strip() == ""):
            logger.warning(
                "task.transition.invariant_violation",
                extra={
                    "error_code": "INVARIANT_VIOLATION",
                    "details": {
                        "task_id": task_id,
                        "from_status": from_status.value,
                        "to_status": to_status.value,
                        "reason": "missing_rollback_reason",
                    },
                },
            )
            raise AppError.invariant_violation(
                "Rollback transitions require a non-empty reason",
                details={"task_id": task_id, "from_status": from_status.value, "to_status": to_status.value},
            )

        if to_status == Status.DONE:
            # Minimum requirement: title must be present (non-blank). DB enforces non-null, but not non-blank.
            if not task.title or task.title.strip() == "":
                logger.warning(
                    "task.invariant_violation",
                    extra={
                        "error_code": "INVARIANT_VIOLATION",
                        "details": {"task_id": task_id, "reason": "missing_title_for_done"},
                    },
                )
                raise AppError.invariant_violation(
                    "Task cannot move to DONE without a title",
                    details={"task_id": task_id},
                )

        now = datetime.utcnow()
        # Status update and TaskEvent insert occur in the same request transaction.
        # If event insert fails, request-level rollback prevents partial state mutation.
        result = session.execute(
            update(Task)
            .where(Task.id == task_id, Task.version == payload.version)
            .values(
                status=to_status.value,
                updated_at=now,
                version=Task.version + 1,
            )
            .execution_options(synchronize_session=False)
        )
        if result.rowcount != 1:
            logger.warning(
                "task.transition.conflict",
                extra={
                    "error_code": "CONFLICT",
                    "details": {"task_id": task_id, "expected_version": payload.version},
                },
            )
            raise AppError.conflict(
                "Task was updated by another request (version mismatch)",
                details={"task_id": task_id, "expected_version": payload.version},
            )

        event = TaskEvent(
            task_id=task_id,
            from_status=from_status.value,
            to_status=to_status.value,
            reason=payload.reason.strip() if payload.reason is not None else None,
        )
        session.add(event)
        session.flush()

        logger.info(
            "task.transition.success",
            extra={
                "details": {
                    "task_id": task_id,
                    "from_status": from_status.value,
                    "to_status": to_status.value,
                }
            },
        )

        return TaskService.get_task(session, task_id)

    @staticmethod
    def list_events(session: Session, task_id: int) -> list[TaskEvent]:
        TaskService.get_task(session, task_id)
        return list(
            session.scalars(
                select(TaskEvent).where(TaskEvent.task_id == task_id).order_by(TaskEvent.created_at)
            ).all()
        )
