import json

from sqlalchemy import text


def _create_project(client, name="P1"):
    res = client.post("/api/projects", json={"name": name, "description": "d"})
    assert res.status_code == 201
    return res.get_json()


def _create_task(client, project_id, title="T1"):
    res = client.post(f"/api/projects/{project_id}/tasks", json={"title": title, "description": "", "priority": 3})
    assert res.status_code == 201
    return res.get_json()


def _assert_error_shape(payload):
    assert set(payload.keys()) == {"error", "message", "details"}
    assert isinstance(payload["error"], str)
    assert isinstance(payload["message"], str)
    assert isinstance(payload["details"], dict)


def test_allowed_transition_succeeds_and_writes_event(client):
    project = _create_project(client)
    task = _create_task(client, project["id"])

    res = client.post(
        f"/api/tasks/{task['id']}/transition",
        json={"version": task["version"], "to_status": "IN_PROGRESS", "reason": "start"},
    )
    assert res.status_code == 200
    updated = res.get_json()
    assert updated["status"] == "IN_PROGRESS"

    events_res = client.get(f"/api/tasks/{task['id']}/events")
    assert events_res.status_code == 200
    events = events_res.get_json()
    assert len(events) == 1
    assert events[0]["from_status"] == "TODO"
    assert events[0]["to_status"] == "IN_PROGRESS"


def test_invalid_transition_returns_invalid_state_transition(client):
    project = _create_project(client)
    task = _create_task(client, project["id"])

    res = client.post(
        f"/api/tasks/{task['id']}/transition",
        json={"version": task["version"], "to_status": "DONE", "reason": "skip"},
    )
    assert res.status_code == 409
    payload = res.get_json()
    _assert_error_shape(payload)
    assert payload["error"] == "INVALID_STATE_TRANSITION"


def test_delete_project_blocked_when_open_tasks_exist(client):
    project = _create_project(client)
    _create_task(client, project["id"])

    res = client.delete(f"/api/projects/{project['id']}")
    assert res.status_code == 409
    payload = res.get_json()
    _assert_error_shape(payload)
    assert payload["error"] == "INVARIANT_VIOLATION"


def test_delete_done_project_cascades_tasks_and_recreated_project_starts_empty(client, app):
    project = _create_project(client)
    task = _create_task(client, project["id"])

    move_to_in_progress = client.post(
        f"/api/tasks/{task['id']}/transition",
        json={"version": task["version"], "to_status": "IN_PROGRESS"},
    )
    assert move_to_in_progress.status_code == 200
    in_progress_task = move_to_in_progress.get_json()

    move_to_done = client.post(
        f"/api/tasks/{task['id']}/transition",
        json={"version": in_progress_task["version"], "to_status": "DONE"},
    )
    assert move_to_done.status_code == 200

    delete_res = client.delete(f"/api/projects/{project['id']}")
    assert delete_res.status_code == 204

    replacement_project = _create_project(client, name="Replacement")
    replacement_tasks_res = client.get(f"/api/projects/{replacement_project['id']}/tasks")
    assert replacement_tasks_res.status_code == 200
    assert replacement_tasks_res.get_json() == []

    with app.extensions["db"].engine.connect() as conn:
        remaining_tasks = conn.execute(
            text("SELECT COUNT(*) FROM tasks WHERE project_id = :project_id"),
            {"project_id": replacement_project["id"]},
        ).scalar_one()
    assert remaining_tasks == 0


def test_validation_error_shape_for_bad_payload(client):
    res = client.post("/api/projects", data=json.dumps({"name": ""}), content_type="application/json")
    assert res.status_code == 400
    payload = res.get_json()
    _assert_error_shape(payload)
    assert payload["error"] == "VALIDATION_ERROR"


def test_not_found_error_shape(client):
    res = client.get("/api/projects/999999")
    assert res.status_code == 404
    payload = res.get_json()
    _assert_error_shape(payload)
    assert payload["error"] == "NOT_FOUND"


def test_optimistic_locking_conflict_on_version_mismatch(client):
    project = _create_project(client)
    task = _create_task(client, project["id"])

    res = client.put(
        f"/api/tasks/{task['id']}",
        json={"version": 999, "title": "new"},
    )
    assert res.status_code == 409
    payload = res.get_json()
    _assert_error_shape(payload)
    assert payload["error"] == "CONFLICT"


def test_transition_endpoint_integration_increments_version(client):
    project = _create_project(client)
    task = _create_task(client, project["id"])

    res1 = client.post(
        f"/api/tasks/{task['id']}/transition",
        json={"version": 1, "to_status": "IN_PROGRESS"},
    )
    assert res1.status_code == 200
    t1 = res1.get_json()
    assert t1["version"] == 2

    res2 = client.post(
        f"/api/tasks/{task['id']}/transition",
        json={"version": 2, "to_status": "DONE"},
    )
    assert res2.status_code == 200
    t2 = res2.get_json()
    assert t2["status"] == "DONE"
    assert t2["version"] == 3


def test_transition_version_conflict_returns_conflict_and_does_not_write_event(client):
    project = _create_project(client)
    task = _create_task(client, project["id"])

    first = client.post(
        f"/api/tasks/{task['id']}/transition",
        json={"version": 1, "to_status": "IN_PROGRESS"},
    )
    assert first.status_code == 200

    stale = client.post(
        f"/api/tasks/{task['id']}/transition",
        json={"version": 1, "to_status": "DONE"},
    )
    assert stale.status_code == 409
    payload = stale.get_json()
    _assert_error_shape(payload)
    assert payload["error"] == "CONFLICT"

    events_res = client.get(f"/api/tasks/{task['id']}/events")
    assert events_res.status_code == 200
    events = events_res.get_json()
    assert len(events) == 1


def test_revert_transition_requires_reason_and_writes_event(client):
    project = _create_project(client)
    task = _create_task(client, project["id"])

    move_to_in_progress = client.post(
        f"/api/tasks/{task['id']}/transition",
        json={"version": 1, "to_status": "IN_PROGRESS"},
    )
    assert move_to_in_progress.status_code == 200
    in_progress_task = move_to_in_progress.get_json()

    revert_without_reason = client.post(
        f"/api/tasks/{task['id']}/transition",
        json={"version": in_progress_task["version"], "to_status": "TODO"},
    )
    assert revert_without_reason.status_code == 409
    revert_error = revert_without_reason.get_json()
    _assert_error_shape(revert_error)
    assert revert_error["error"] == "INVARIANT_VIOLATION"

    revert_with_reason = client.post(
        f"/api/tasks/{task['id']}/transition",
        json={"version": in_progress_task["version"], "to_status": "TODO", "reason": "Need to re-check requirements"},
    )
    assert revert_with_reason.status_code == 200
    reverted_task = revert_with_reason.get_json()
    assert reverted_task["status"] == "TODO"

    events_res = client.get(f"/api/tasks/{task['id']}/events")
    assert events_res.status_code == 200
    events = events_res.get_json()
    assert len(events) == 2
    assert events[1]["from_status"] == "IN_PROGRESS"
    assert events[1]["to_status"] == "TODO"
    assert events[1]["reason"] == "Need to re-check requirements"


def test_revert_transition_rejects_whitespace_only_reason(client):
    project = _create_project(client)
    task = _create_task(client, project["id"])

    move_to_in_progress = client.post(
        f"/api/tasks/{task['id']}/transition",
        json={"version": 1, "to_status": "IN_PROGRESS"},
    )
    assert move_to_in_progress.status_code == 200
    in_progress_task = move_to_in_progress.get_json()

    revert_with_blank_reason = client.post(
        f"/api/tasks/{task['id']}/transition",
        json={"version": in_progress_task["version"], "to_status": "TODO", "reason": "   "},
    )
    assert revert_with_blank_reason.status_code == 409
    payload = revert_with_blank_reason.get_json()
    _assert_error_shape(payload)
    assert payload["error"] == "INVARIANT_VIOLATION"
