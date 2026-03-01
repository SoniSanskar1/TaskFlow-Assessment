from __future__ import annotations

from flask import Blueprint, jsonify, request, g

from app.schemas import TaskOut, TaskUpdate, TaskTransitionRequest, TaskEventOut, parse_json
from app.services import TaskService


bp = Blueprint("tasks", __name__, url_prefix="/api/tasks")


@bp.get("/<int:task_id>")
def get_task(task_id: int):
    task = TaskService.get_task(g.db, task_id)
    return jsonify(TaskOut.model_validate(task).model_dump())


@bp.put("/<int:task_id>")
def update_task(task_id: int):
    payload = parse_json(request, TaskUpdate)
    task = TaskService.update_task(g.db, task_id, payload)
    return jsonify(TaskOut.model_validate(task).model_dump())


@bp.delete("/<int:task_id>")
def delete_task(task_id: int):
    TaskService.delete_task(g.db, task_id)
    return ("", 204)


@bp.post("/<int:task_id>/transition")
def transition_task(task_id: int):
    payload = parse_json(request, TaskTransitionRequest)
    task = TaskService.transition_task(g.db, task_id, payload)
    return jsonify(TaskOut.model_validate(task).model_dump())


@bp.get("/<int:task_id>/events")
def list_task_events(task_id: int):
    events = TaskService.list_events(g.db, task_id)
    return jsonify([TaskEventOut.model_validate(e).model_dump() for e in events])
