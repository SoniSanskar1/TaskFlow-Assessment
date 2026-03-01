# Architecture

TaskFlow is intentionally small. The design goal is not just to make it work, but to keep it easy to understand as it changes. The system is organized around clear boundaries, explicit workflow rules, and layered validation so that new changes are less likely to break existing behavior.

## Layering and boundaries

A simple rule drives the backend structure: controllers should receive requests, validate input, and call services. Business rules should not leak into controllers or ORM models.

```text
backend/app/
  api/        HTTP routing only (Flask blueprints). No business rules.
  schemas/    Request/response contracts (Pydantic). Validation + serialization.
  services/   Business logic, invariants, orchestration, optimistic locking.
  domain/     Pure workflow definitions (FSM transition map).
  models/     SQLAlchemy models only (tables + DB constraints). No rules.
  db/         Engine + session factory + Alembic integration.
```

That separation keeps the code predictable:

- `api/` is responsible for transport concerns
- `schemas/` defines the external contract
- `services/` owns correctness and workflow enforcement
- `domain/` holds pure workflow rules
- `models/` represent persistence only

This is enforced mainly through discipline and supported by tests.

## Request lifecycle

A typical request flows through the system like this:

1. `before_request` creates a SQLAlchemy session and assigns a `request_id`.
2. The controller parses JSON and validates it with a Pydantic schema.
3. The controller calls a service method.
4. The service loads the necessary records, applies workflow rules and invariants, performs writes, and records audit events when needed.
5. `teardown_request` commits on success and rolls back on failure.

This keeps HTTP concerns separate from business behavior and makes failures easier to reason about.

## Workflow correctness (FSM)

Task status changes are defined explicitly in `domain/workflow.py` using a finite state machine style transition map.

Current statuses:

- `TODO`
- `IN_PROGRESS`
- `DONE`

Allowed transitions:

- `TODO -> IN_PROGRESS`
- `IN_PROGRESS -> DONE`

Anything outside that path is rejected with a stable `INVALID_STATE_TRANSITION` error. The point is to make workflow behavior explicit instead of scattering status checks across the codebase.

## Invariants and invalid state prevention

Beyond simple schema validation, the service layer enforces business rules that protect the system from invalid states.

Examples:

- A project cannot be deleted while it still has tasks that are not `DONE`.
- A task cannot transition to `DONE` unless required data is present, at minimum a non-blank `title`.

The database also adds defensive constraints to reduce invalid persisted states. For example:

- `tasks.status` must be one of `TODO`, `IN_PROGRESS`, or `DONE`
- `tasks.priority` must be between 1 and 5
- `tasks.version >= 1`

The service layer is still the main place for enforcing business correctness, but database constraints act as an additional safety net.

## Interface safety

Writes are protected at two levels.

1. The schema layer validates payload shape, types, required fields, and basic constraints.
2. The service layer enforces invariants and domain-specific rules.

That combination matters because schemas alone cannot safely express all workflow rules, and services alone should not be responsible for basic payload shape checking.

## Optimistic locking

Task updates use optimistic locking through the `version` field.

- Clients must send the expected version for writes such as `PUT` and `/transition`.
- The update runs with a condition like `WHERE id = :id AND version = :expected_version`.
- If no row is updated, the system returns `CONFLICT`.

This avoids silent last-write-wins behavior and makes concurrent write issues visible and diagnosable.

## Error handling

The backend uses a centralized error handler so failures always follow the same shape:

```json
{ "error": "ERROR_CODE", "message": "...", "details": {} }
```

Expected failures are raised as typed `AppError` instances from the service layer and serialized consistently at the edge. That keeps the API contract stable across validation errors, not-found cases, conflicts, and invariant violations.

## Observability

Failures should not be invisible. Structured logs are emitted as JSON and include useful context such as:

- `request_id`
- `method`
- `path`
- `error_code`
- `details`

At a minimum, the backend makes these situations visible in logs:

- transition attempts and successes
- validation failures
- invariant violations
- optimistic locking conflicts

This makes debugging easier without pushing business logic into the wrong layers.

## Extension approach

The architecture is meant to support change without eroding boundaries.

For example, if a new workflow status like `BLOCKED` were added, the expected path would be:

- update the transition rules in `domain/workflow.py`
- adjust service logic if new invariants are needed
- expand schemas and constraints where appropriate
- add tests covering both allowed and rejected behavior

The key idea is that new behavior should have an obvious home, rather than spreading across controllers, models, and ad hoc conditionals.
