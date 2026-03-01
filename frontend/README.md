# TaskFlow Frontend (React)

## Run locally

```bash
npm install
npm run dev
```

Environment variables:

- `VITE_API_BASE` (default: `http://localhost:5000`)

Example:

```bash
export VITE_API_BASE=http://localhost:5000
npm run dev
```

## UI scope

- list/create projects
- list/create tasks per project
- transition task status
- view task events
- show stable API errors clearly

## Notes

- API calls remain centralized in `src/api/apiClient.ts` (with compatibility exports in `src/api/taskflow.ts`).
- Validation/alert mapping helpers are isolated in `src/app/formUtils.ts` and `src/app/alerts.ts` for easier maintenance.

## Verification

```bash
npm run test
npm run build
```

Manual smoke checks:

- create project
- create task (including invalid priority > 5)
- transition task
- delete project with open tasks (should fail with clear toast)

## Known Tradeoffs

- Main UI still lives in one page component (`src/App.tsx`), but high-risk logic has been extracted to helpers.
- Frontend observability is currently user-facing toasts; no telemetry pipeline is configured.
