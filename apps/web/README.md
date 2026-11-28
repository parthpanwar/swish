# SWISH web

Next.js (App Router) + TypeScript + Tailwind, styled as "The Scouting Archive" (`docs/08-design-system.md`).
It reads everything from the SWISH API; it has no data of its own.

## Run locally

Postgres must be running (see `docs/HANDOFF.md`). Then, from the repo root:

```bash
export SWISH_DATABASE_URL="postgresql+psycopg://$(whoami)@localhost:5433/swish"
uv run uvicorn swish.api.app:app --port 8000
```

and in another terminal:

```bash
cd apps/web && npm install && npm run dev
```

Open http://localhost:3000. Set `SWISH_API_URL` if the API is not on `http://localhost:8000`.

## Pages

- `/`: payroll board, every team's 2026-27 payroll estimate and range against the cap, tax and aprons.
- `/teams/[abbr]`: payroll ledger. Each salary shows its kind (observed, assumed with range, or missing),
  the method behind it, and the cited source.
- `/players?q=`: player search (accents optional).
- `/players/[id]`: player file: season-by-season stats, Synergy play types, defensive matchups.

## API types

`src/lib/api-types.ts` is generated from the API's OpenAPI schema. With the API running:

```bash
npm run gen:api
```

## Checks

```bash
npx tsc --noEmit && npm run lint && npm run build
```
