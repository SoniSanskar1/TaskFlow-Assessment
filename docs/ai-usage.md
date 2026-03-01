AI Usage and Engineering Ownership

AI was used to speed up delivery in a 48-hour window, while correctness and design decisions stayed fully owned by me.

Where AI helped

Boilerplate scaffolding: Flask blueprints, schema shells, basic test setup, documentation drafts

Idea generation: candidate refactors, edge cases to test (conflicts, invalid transitions, invariant violations)

Reducing repetition: repetitive CRUD wiring and error-handling structure

What I decided and implemented deliberately

The workflow model (FSM) and allowed transitions, including the rollback extension

Invariants (e.g., project delete rule, DONE gatekeeping, rollback reason requirement)

Stable error contract and error codes (VALIDATION_ERROR, CONFLICT, INVALID_STATE_TRANSITION, etc.)

Service-layer enforcement (no business rules in controllers or ORM models)


Rollback behavior: I chose to require a non-empty reason and to always emit a TaskEvent for auditability

Concurrency: I enforced optimistic locking with version and added tests to prove CONFLICT behavior

Safety contract: I validated that all failures return the same error shape across validation, not found, conflicts, and invariants

Guardrails used while working with AI

AI suggestions were treated as drafts only nothing merged without review

No AI-driven changes to workflow/invariants unless I explicitly requested it

Any behavior change required matching test coverage

Before finalizing, I ran the test suite and manually verified key API responses and logs

Accountability

I'm responsible for the final architecture, correctness, and production readiness. AI accelerated implementation, but it did not own decisions or validation of behavior.
