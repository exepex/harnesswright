# Notes for coding agents

Facts about this repository and how the online team works. Read `README.md` first for the stack and commands.

## Commands

- Install: `npm ci`
- Build: `npm run build`
- Test: `npm test` (needs no database; the query layer is replaced in tests)
- Lint and format check: `npm run lint`

## Layout

- `src/routes/` HTTP handlers only; they call `src/appointments.ts` and never query the database themselves.
- `src/appointments.ts` holds the booking logic. `src/db.ts` is the only module that talks to Postgres.
- `test/` mirrors `src/`, one test file per module.

## Code style

- TypeScript `strict` mode. No `any` in new code.
- Prettier with the settings in `package.json`; 2-space indent, single quotes.
- SQL lives in `src/db.ts` as parameterised queries. No string-built SQL.
- Dates and times are stored in UTC and shown in clinic local time (Europe/London).

## People

- Product owner: Maren Oakes. She sets priorities for the online team and owns the pages in `docs/`.
- Engineering lead: Jonah Pike.
- Clinical operations manager: Helen Castell. She keeps the clinic handbook in `handbook/`.
- Clinic managers: one per clinic, listed in `handbook/README.md`.

## Where work goes

- Requests from the business arrive as briefs in `docs/briefs/`, written or signed off by Maren Oakes.
- Work is tracked on the team board ("Online booking"); each card links its brief.
- Every change goes through a pull request; Jonah Pike or another engineer reviews it.

## Who approves what

- Plans: Maren Oakes approves every plan before engineering starts on it.
- Changes to booking rules (what can be booked online, notice periods, fees): Helen Castell, in the handbook.
- Releases to production: Jonah Pike, on Tuesdays and Thursdays.

## Business sources

- Product pages in `docs/`: briefs, stats, meeting notes, decisions and an archive. Owned by Maren Oakes.
- The clinic handbook in `handbook/`: the booking rules. Owned by Helen Castell.
