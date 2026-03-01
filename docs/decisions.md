# Decisions

This document captures the main technical choices behind TaskFlow and why they were made.

The project was built in a short time window, so the goal was not to create the most abstract or feature-rich design. The goal was to make something small, correct, and easy to reason about.

## 1. Flask with Blueprints

**Decision:** use Flask with Blueprints for routing.

**Why:**

- Flask keeps the backend lightweight and fast to iterate on.
- Blueprints make it easy to organize endpoints by resource.
- For a project of this size, it gives enough structure without adding unnecessary framework complexity.

**Tradeoff:**

Flask is intentionally unopinionated, so clean boundaries have to be enforced through project structure, conventions, and tests rather than by the framework itself.

## 2. Pydantic at the boundary

**Decision:** use Pydantic v2 for request validation and response serialization.

**Why:**

- It gives clear and explicit API contracts.
- It improves interface safety by validating payload shape and types early.
- It makes it easier to normalize validation failures into one stable error contract.

## 3. Business rules live in `services/`

**Decision:** keep workflow rules and invariants in the service layer, not in controllers or ORM models.

**Why:**

- It avoids duplicating rules across endpoints.
- It prevents the codebase from drifting into fat controllers or fat models.
- It makes correctness easier to test without going through HTTP every time.

This was one of the most important design choices in the project.

## 4. Workflow rules live in `domain/`

**Decision:** define the workflow in `domain/workflow.py` as a finite-state transition map.

**Why:**

- It creates one obvious place to understand allowed transitions.
- It keeps workflow behavior explicit instead of buried in conditionals.
- It makes future changes, like introducing a `BLOCKED` state, easier to make safely.

## 5. SQLAlchemy ORM with configurable database URL

**Decision:** use SQLAlchemy ORM and support `DATABASE_URL`.

**Why:**

- SQLite works well for local development and tests.
- A configurable database URL keeps the project ready for Postgres without changing application code.
- SQLAlchemy gives a clear and maintainable persistence layer without being too low-level.

## 6. Alembic for migrations

**Decision:** include Alembic and an initial migration from the start.

**Why:**

- It makes schema evolution explicit and reviewable.
- It avoids treating the database as an afterthought.
- It keeps the path to a real deployment environment more realistic.

## 7. Optimistic locking with `version`

**Decision:** use a numeric `Task.version` and require it on writes.

**Why:**

- It protects against silent data loss from concurrent updates.
- It makes concurrency failures visible through a stable `CONFLICT` response.
- It is simple to reason about and easy to test.

## 8. Centralized error contract

**Decision:** all expected failures return the same shape:

```json
{ "error": "CODE", "message": "...", "details": {} }
```

**Why:**

- It keeps the API predictable for the frontend.
- It makes error handling simpler and safer.
- It avoids one-off response formats for different failure types.

## 9. Structured logs with request IDs

**Decision:** emit structured JSON logs and include a request ID on each request.

**Why:**

- It makes failures easier to trace across layers.
- It improves diagnosability without much complexity.
- It helps show that observability was considered as part of correctness, not as a later add-on.

## Final note

Across all of these decisions, the guiding principle was consistency over cleverness. The project is intentionally small, but the structure is designed so that new behavior has a clear place to live and correctness rules remain visible.
