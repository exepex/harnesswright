# AGENTS.md

Guidance for coding agents working in this repo.

## Commands

- `npm install`
- `npm run dev` — start with hot reload
- `npm test` — Vitest, must pass before any PR
- `npm run lint` — ESLint + Prettier check
- `npm run typecheck` — `tsc --noEmit`
- `npm run db:migrate` — run Knex migrations against Postgres (see `.env.example`)

## Layout

- `src/routes/` HTTP handlers, one file per area (`tenant.ts`, `landlord.ts`, `staff.ts`)
- `src/services/` business logic; routes call services, services call `src/db/`
- `src/db/` Knex queries and migrations (`src/db/migrations/`)
- `test/` mirrors `src/services/`
- `docs/` business documents; `docs/policies/` are the official company policies
- `plans/<slug>/` feature plans and specs, one folder per feature

## Style

- TypeScript strict mode. No `any` without a comment saying why.
- Prettier defaults, 2-space indent, single quotes.
- Dates are stored in UTC and shown in Europe/London.
- Money in pence as integers.
- Every tenant- or landlord-facing string goes in `src/copy.ts` so Comms can review it.

## Ownership

- Product: Hannah Okafor
- Engineering: Rob Lindqvist (lead), Sasha Mehta
- Property management lead: Gary Doyle
- Maintenance coordinator: Leanne Price
- Compliance: Imran Shah

Ask Imran before changing anything that touches gas, electrical or fire safety records.
