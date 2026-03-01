# TaskFlow AI Guidance (agents.md)

This file constrains AI-assisted changes so the codebase stays correct and maintainable.

## Non-negotiable rules

1. **Business rules must never live in controllers or SQLAlchemy models.**
   - Controllers (`backend/app/api/`) only do routing + schema validation + service calls.
   - ORM models (`backend/app/models/`) contain only persistence concerns and DB constraints.
   - Workflow and invariants live in `backend/app/services/` and reference `backend/app/domain/`.

2. **All writes require dual-layer protection.**
   - Schema validation (Pydantic) must reject bad payload shapes.
   - Service validation must enforce invariants and cross-field rules.
   - Add/adjust DB constraints when they materially reduce invalid states.

3. **Stable error contract is mandatory.**
   - All errors must return `{ error, message, details }`.
   - Use these error codes only (unless adding a new one is explicitly justified):
     - `VALIDATION_ERROR`, `NOT_FOUND`, `INVALID_STATE_TRANSITION`, `INVARIANT_VIOLATION`, `CONFLICT`

4. **Any new capability must include tests.**
   - Unit tests for `domain/` and `services/`.
   - Integration tests for endpoints (Flask test client + SQLite).

5. **No feature padding.**
   - Only add functionality that improves correctness, safety, resilience, tests, or observability.

## Coding standards

- Prefer clear, explicit code over clever abstractions.
- Keep functions small and single-responsibility.
- Raise typed `AppError` from the service layer for expected failures.
- Do not leak SQLAlchemy exceptions directly to the API surface.
- Log failures with `error_code` and structured `details`.

## Workflow extension protocol (example: adding BLOCKED)

When adding a new workflow state or transition:

1. Update `backend/app/domain/workflow.py`:
   - Add the new status enum
   - Update the transition map
   - Add unit tests validating allowed/blocked transitions
2. Update `backend/app/services/task_service.py`:
   - Add any invariants for the new status (if needed)
   - Add/adjust audit event behavior
3. Update DB constraints:
   - Expand `ck_tasks_status` and related event constraints
   - Generate a new Alembic migration
4. Update API schema enums and response serialization.
5. Add integration tests for the new `/transition` behavior.

## Mandatory verification checklist

Before committing any change:

- `pytest -q` passes.
- Error responses follow the stable contract.
- Logs include `request_id` and `error_code` (where applicable).
- No business rules were introduced into controllers or models.
