# Walkthrough Video Guide

This document is meant to help record the walkthrough video in a way that is clear, efficient, and aligned to the assessment criteria.

The goal of the video is not just to show that the app runs. It should show that the system is structured well, enforces correctness, and remains understandable under change.

## Recording approach

Choose whatever is fastest and most reliable for you.

### Option A: Loom

- Record screen and microphone
- Camera is optional
- Share the final recording as an unlisted link and add it to the root `README.md`

### Option B: OBS Studio

- Record display + audio
- Export as MP4
- Upload to Drive or YouTube (unlisted)
- Add the link to the root `README.md`

### Option C: Xbox Game Bar (Windows)

- Press `Win + G`
- Open the capture panel
- Start recording
- Upload the video and link it in `README.md`

## Suggested video structure

A 10 to 15 minute walkthrough is enough.

### 0:00 to 0:45 — What the project is

Start by framing TaskFlow simply:

- it is a correctness-first workflow system
- projects contain tasks
- tasks move through a strict state machine

Call out the key evaluation points early:

- clean boundaries
- workflow correctness
- invariants
- stable error handling
- tests
- observability

## 0:45 to 3:00 — Show the architecture

Open the repository and walk through the backend folders:

- `backend/app/api/`
- `backend/app/schemas/`
- `backend/app/services/`
- `backend/app/domain/`
- `backend/app/models/`
- `backend/app/observability.py`
- `backend/app/__init__.py`

What to explain:

- controllers only handle HTTP concerns
- schemas validate contracts
- services own business rules and invariants
- domain holds workflow rules
- models stay focused on persistence

A good line to say here is:

> Business rules are not spread across the application. They live in services and use the domain workflow definitions.

## 3:00 to 5:00 — Show workflow correctness

Open `backend/app/domain/workflow.py` and explain:

- the available statuses
- the allowed transitions
- how invalid transitions are rejected explicitly

Then open `backend/app/services/task_service.py` and point out:

- task lookup
- version checks for optimistic locking
- transition validation
- audit event creation

The message here should be that correctness is enforced deliberately, not assumed.

## 5:00 to 9:00 — Live API demo

Start the backend:

```bash
cd backend
python run.py
```

Then demonstrate a few important flows from another terminal.

### Create a project

```bash
curl -s -X POST http://localhost:5000/api/projects \
  -H 'Content-Type: application/json' \
  -d '{"name":"Demo Project","description":"Walkthrough"}' | jq
```

### Create a task

Replace `PROJECT_ID`:

```bash
curl -s -X POST http://localhost:5000/api/projects/PROJECT_ID/tasks \
  -H 'Content-Type: application/json' \
  -d '{"title":"First task","description":"","priority":3}' | jq
```

### Show an allowed transition and audit event

Replace `TASK_ID` and `VERSION`:

```bash
curl -s -X POST http://localhost:5000/api/tasks/TASK_ID/transition \
  -H 'Content-Type: application/json' \
  -d '{"to_status":"IN_PROGRESS","version":VERSION,"reason":"Start work"}' | jq

curl -s http://localhost:5000/api/tasks/TASK_ID/events | jq
```

Call out that the transition succeeds and a `TaskEvent` is written for auditability.

### Show an invalid transition

For example, try an illegal move like `DONE -> TODO` or skip directly to `DONE` from a new task:

```bash
curl -s -X POST http://localhost:5000/api/tasks/TASK_ID/transition \
  -H 'Content-Type: application/json' \
  -d '{"to_status":"TODO","version":VERSION,"reason":"Invalid"}' | jq
```

Point out:

- the stable error shape
- the `INVALID_STATE_TRANSITION` error code

### Show delete blocked by invariant

```bash
curl -i -X DELETE http://localhost:5000/api/projects/PROJECT_ID
```

Point out:

- deletion is blocked while open tasks exist
- the error code is `INVARIANT_VIOLATION`

### Show optimistic locking conflict

Use an old version value:

```bash
curl -s -X PUT http://localhost:5000/api/tasks/TASK_ID \
  -H 'Content-Type: application/json' \
  -d '{"title":"Update","version":0}' | jq
```

Point out:

- the response returns `CONFLICT`
- concurrency is handled explicitly instead of silently overwriting data

## 9:00 to 11:00 — Frontend demo

Start the frontend:

```bash
cd frontend
npm run dev
```

Show:

- creating a project
- creating a task
- transitioning task status
- selecting a task to view the audit trail
- triggering a validation error and showing field-level validation / toast feedback

## 11:00 to 13:00 — Tests and verification

Run the backend tests:

```bash
cd backend
pytest -q
```

If useful, briefly open the test files and point out the important scenarios:

- allowed transition creates event
- invalid transition returns correct error code
- project delete is blocked by invariant
- validation errors keep a stable shape
- version mismatch returns `CONFLICT`

If you added frontend tests, mention those as well.

## 13:00 to 15:00 — Observability, AI usage, and extension path

Show or mention:

- backend logs as structured JSON
- `request_id` propagation
- `docs/ai-usage.md`
- `agents.md`

Then explain how a change like adding `BLOCKED` would be handled:

- update workflow rules in `domain/`
- adjust service invariants if needed
- update schemas and constraints where relevant
- add tests for both valid and invalid behavior

This reinforces that the architecture is designed for controlled change.

## Final submission checklist

Before submitting, confirm:

- video link is added to the root `README.md`
- backend tests pass
- frontend runs
- backend runs
- docs are present and consistent
- key errors and invariants are demonstrated in the walkthrough
