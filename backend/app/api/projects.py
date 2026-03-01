from __future__ import annotations

from flask import Blueprint, jsonify, request, g

from app.schemas import ProjectCreate, ProjectOut, ProjectUpdate, TaskCreate, TaskOut, parse_json
from app.services import ProjectService, TaskService


bp = Blueprint("projects", __name__, url_prefix="/api/projects")


@bp.get("")
def list_projects():
    projects = ProjectService.list_projects(g.db)
    return jsonify([ProjectOut.model_validate(p).model_dump() for p in projects])


@bp.post("")
def create_project():
    payload = parse_json(request, ProjectCreate)
    project = ProjectService.create_project(g.db, payload)
    return jsonify(ProjectOut.model_validate(project).model_dump()), 201


@bp.get("/<int:project_id>")
def get_project(project_id: int):
    project = ProjectService.get_project(g.db, project_id)
    return jsonify(ProjectOut.model_validate(project).model_dump())


@bp.put("/<int:project_id>")
def update_project(project_id: int):
    payload = parse_json(request, ProjectUpdate)
    project = ProjectService.update_project(g.db, project_id, payload)
    return jsonify(ProjectOut.model_validate(project).model_dump())


@bp.delete("/<int:project_id>")
def delete_project(project_id: int):
    ProjectService.delete_project(g.db, project_id)
    return ("", 204)


@bp.get("/<int:project_id>/tasks")
def list_project_tasks(project_id: int):
    tasks = TaskService.list_tasks_for_project(g.db, project_id)
    return jsonify([TaskOut.model_validate(t).model_dump() for t in tasks])


@bp.post("/<int:project_id>/tasks")
def create_project_task(project_id: int):
    payload = parse_json(request, TaskCreate)
    task = TaskService.create_task(g.db, project_id, payload)
    return jsonify(TaskOut.model_validate(task).model_dump()), 201
