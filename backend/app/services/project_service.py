from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Project, Task
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.services.exceptions import AppError


class ProjectService:
    @staticmethod
    def list_projects(session: Session) -> list[Project]:
        return list(session.scalars(select(Project).order_by(Project.created_at.desc())).all())

    @staticmethod
    def create_project(session: Session, payload: ProjectCreate) -> Project:
        project = Project(name=payload.name, description=payload.description)
        session.add(project)
        session.flush()  # allocate ID
        return project

    @staticmethod
    def get_project(session: Session, project_id: int) -> Project:
        project = session.get(Project, project_id)
        if not project:
            raise AppError.not_found("Project not found", details={"project_id": project_id})
        return project

    @staticmethod
    def update_project(session: Session, project_id: int, payload: ProjectUpdate) -> Project:
        project = ProjectService.get_project(session, project_id)
        fields = payload.model_fields_set

        if "name" in fields and payload.name is not None:
            project.name = payload.name
        if "description" in fields:
            project.description = payload.description

        session.flush()
        return project

    @staticmethod
    def delete_project(session: Session, project_id: int) -> None:
        logger = logging.getLogger(__name__)
        project = ProjectService.get_project(session, project_id)

        has_open_task = session.scalars(
            select(Task.id).where(Task.project_id == project_id, Task.status != "DONE").limit(1)
        ).first()
        if has_open_task is not None:
            logger.warning(
                "project.delete.invariant_violation",
                extra={
                    "error_code": "INVARIANT_VIOLATION",
                    "details": {"project_id": project_id, "reason": "open_tasks_exist"},
                },
            )
            raise AppError.invariant_violation(
                "Project cannot be deleted while it has tasks not in DONE",
                details={"project_id": project_id},
            )

        session.delete(project)
