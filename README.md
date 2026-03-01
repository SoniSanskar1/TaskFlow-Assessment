# TaskFlow

TaskFlow is a Flask-based workflow system built to prioritize correctness, safe state transitions, and operational clarity.

## Scope

- Projects
- Tasks under projects
- Workflow state machine with correction flows:
  - Forward: `TODO -> IN_PROGRESS -> DONE`
  - Revert: `IN_PROGRESS -> TODO`, `DONE -> IN_PROGRESS`
- Task audit trail (`TaskEvent`) written on every successful status transition
- Strict invariants:
  - Project delete is blocked if any task is not `DONE`
  - Invalid transitions return a stable error contract
  - Rollback transitions require a reason
  - Optimistic locking via `Task.version` prevents lost updates

## Architecture Overview

The backend is intentionally layered so behavior is easy to reason about and hard to misuse:

- `backend/app/api/`: HTTP routing only (request parsing, response serialization, service calls)
- `backend/app/schemas/`: Pydantic contracts and shape validation
- `backend/app/services/`: business rules, invariants, write orchestration
- `backend/app/domain/`: centralized workflow transition definitions
- `backend/app/models/`: persistence mapping and DB constraints
- `backend/tests/`: domain unit tests and API integration tests

Design intent: business logic lives in services/domain, not in controllers or ORM models.

## Transaction Atomicity

Each request runs in one SQLAlchemy session (`before_request` attaches session; `teardown_request` commits or rolls back).

For `POST /api/tasks/{taskId}/transition`:

- task status/version update and `TaskEvent` insert are executed in the same request transaction
- if any step fails, the request is rolled back and no partial transition is committed

This guarantees transition state and audit event stay consistent.

## API Overview

- Projects
  - `GET /api/projects`
  - `POST /api/projects`
  - `GET /api/projects/{projectId}`
  - `PUT /api/projects/{projectId}`
  - `DELETE /api/projects/{projectId}` (blocked when non-DONE tasks exist)

- Tasks
  - `GET /api/projects/{projectId}/tasks`
  - `POST /api/projects/{projectId}/tasks`
  - `GET /api/tasks/{taskId}`
  - `PUT /api/tasks/{taskId}` (requires `version`)
  - `DELETE /api/tasks/{taskId}`
  - `POST /api/tasks/{taskId}/transition` (requires `version`, writes `TaskEvent`)
  - `GET /api/tasks/{taskId}/events`

## Stable Error Contract

All errors return:

```json
{
  "error": "ERROR_CODE",
  "message": "Human readable explanation",
  "details": {}
}
```

Implemented error codes:

- `VALIDATION_ERROR`
- `NOT_FOUND`
- `INVALID_STATE_TRANSITION`
- `INVARIANT_VIOLATION`
- `CONFLICT`

## Interface Safety

Safety is enforced at multiple boundaries:

- request schemas reject malformed payloads
- service layer enforces workflow and invariants
- DB constraints reject invalid persisted state

DB-level constraints include:

- `tasks.title` is `NOT NULL`
- `tasks.status` has `CHECK status IN ('TODO','IN_PROGRESS','DONE')`
- `tasks.priority` has `CHECK priority BETWEEN 1 AND 5`
- `tasks.version` has `CHECK version >= 1`
- `task_events.from_status` and `task_events.to_status` each have `CHECK ... IN ('TODO','IN_PROGRESS','DONE')`

## Change Resilience

The system is designed so workflow changes stay localized:

- transition rules are centralized in `domain/workflow.py`
- transition orchestration remains in one service path (`TaskService.transition_task`)
- status mutations are routed through `/transition` and version-checked
- tests cover both allowed/disallowed paths and conflict behavior

Typical workflow changes are isolated to:

1. domain transition map
2. service invariants
3. tests
4. API/docs updates

## Design Tradeoffs

- REST instead of WebSocket:
  - Current workload is request/response CRUD + transitions; realtime push is not required for correctness.
  - REST keeps infrastructure and failure modes simpler for this assessment scope.

- Optimistic locking instead of pessimistic locking:
  - Contention profile is expected to be low-to-moderate.
  - Version checks avoid long-held locks and are easier to scale horizontally.

- Monolith instead of microservices:
  - Domain is compact and tightly related (projects/tasks/transitions/audit).
  - Monolith reduces operational overhead and speeds iteration while preserving clean boundaries.

- Snapshot + event log instead of full event sourcing:
  - Current needs are served by current task snapshot + `TaskEvent` audit trail.
  - Full event sourcing adds replay/projection complexity not required for this scope.

- String enums for state:
  - Strings + DB `CHECK` constraints are simple, explicit, and portable across environments.
  - Native DB enums can be introduced later if operationally justified.

## Known Limitations

- No authentication/authorization model (out of scope for this exercise).
- No background worker or outbox pattern for external side effects.
- SQLite is used for local/dev validation; production tuning for Postgres is not shown.
- Some timestamps still use `datetime.utcnow()` and should be migrated to timezone-aware UTC.
- Frontend build currently emits a bundle size warning and can be chunk-optimized.

## Scaling Considerations

- Move to Postgres in production (already supported by SQLAlchemy setup).
- Add indexes based on observed query patterns for project/task/event listing.
- Introduce pagination for large task/event lists.
- Add caching and read replicas only when profiling shows read bottlenecks.
- Keep transition endpoint idempotency expectations explicit at API boundary.

## Verification

Run tests:

```bash
cd backend
pytest -q
```

Current suite includes:

- invalid transition returns `INVALID_STATE_TRANSITION`
- optimistic lock conflict returns `CONFLICT`
- revert transition requires reason and writes event

Additional high-value tests recommended:

1. Transition conflict: stale `version` on `/transition` returns `CONFLICT` and does not append event.
2. Transaction atomicity: if event insert fails, task status/version remains unchanged after rollback.
3. Forward transition with blank reason stores `null` reason (not whitespace payload).
4. Transition attempts on missing task return `NOT_FOUND` with stable error shape.
5. Invalid persisted status (defensive path) returns `INVARIANT_VIOLATION`.

## AI Usage and Guidance

- AI was used for scaffolding and implementation acceleration.
- Domain rules and invariants were manually defined and reviewed.
- AI outputs were treated as drafts and reviewed before merge.
- AI is not allowed to modify domain invariants without explicit intent and matching test updates.
- Changes must preserve transition semantics and stable error contracts.

See:

- `docs/architecture.md`
- `docs/decisions.md`
- `docs/ai-usage.md`
- `agents.md`
