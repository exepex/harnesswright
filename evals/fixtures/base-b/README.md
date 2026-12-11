# Northgate booking app

The online booking app for pet owners of Northgate Veterinary Group. Owners book, move and cancel appointments
at our four clinics: Riverside, Hollow Lane, Eastfield and Marsh Road.

Owned by the Northgate online team. Product owner: Maren Oakes.

## Stack

- TypeScript on Node 20, Express for the HTTP API
- Postgres, reached through the small query layer in `src/db.ts`
- Jest for tests

## Getting started

```sh
npm ci
export DATABASE_URL=postgres://localhost/northgate_booking
npm run db:migrate
npm run dev                 # http://localhost:3000
```

## Commands

| Command | What it does |
|---|---|
| `npm run build` | Compile TypeScript to `dist/` |
| `npm test` | Run the Jest tests |
| `npm run lint` | ESLint and Prettier check |
| `npm run dev` | Start the API with reload |

## Layout

- `src/` the API: `app.ts` wires Express, `routes/` holds the HTTP handlers, `appointments.ts` the booking logic,
  `db.ts` the query layer
- `test/` Jest tests, one file per module
- `docs/` product pages: briefs, stats, meeting notes, decisions, archive
- `handbook/` the clinic handbook, kept by clinical operations: the booking rules the app must follow
