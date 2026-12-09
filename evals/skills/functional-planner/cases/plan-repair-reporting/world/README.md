# Keystone Portal

The tenant and landlord portal for Keystone Lettings & Management. Tenants view their tenancy, pay rent
and download documents. Landlords see statements and their properties. Property managers use the
internal back-office screens under `/staff`.

## Getting started

```bash
npm install
cp .env.example .env
npm run db:migrate
npm run dev
```

The app runs on http://localhost:3000. Seed data: `npm run db:seed` (two landlords, 12 units, 15 tenants).

## Folders

- `src/` Express + TypeScript server
- `test/` Vitest tests
- `docs/` business docs (product, policy, research, meeting notes)
- `plans/` feature plans

Team: #portal on Slack.
