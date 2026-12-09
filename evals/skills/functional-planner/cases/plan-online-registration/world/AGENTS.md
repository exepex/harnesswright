# AGENTS.md

For coding agents and new volunteer developers.

## Commands

- Build: `go build ./...` (Go 1.22)
- Test: `go test ./...`
- Vet and format: `go vet ./...` and `gofmt -l .` (must print nothing)
- Run an import: `go run ./cmd/leagued -import <file.csv>`

## Layout

- `cmd/leagued/` the command-line entry point
- `internal/registration/` player and guardian records, age groups, CSV import
- `internal/fees/` fee rules (sibling discount, late fee, assistance)
- `internal/teams/` team formation and rosters
- `internal/store/` SQLite storage
- `docs/` association documents: board decisions, policies, ops notes, data
- `plans/<slug>/` plans for new features, one folder each

## Style

- Standard Go style; `gofmt` is the law. Table-driven tests.
- Money in cents (`int64`).
- No personal data in test fixtures: use obviously fake names.
- Keep dependencies to the standard library plus `modernc.org/sqlite` unless the tech lead agrees.

## Ownership (all volunteers)

- Tech lead: Dev Raman
- Registrar: Carla Mendes (owns registration process and data)
- Treasurer: Paul Whitaker (fees, refunds, assistance)
- Safeguarding officer: Joanne Kirby (coach checks, child data)
- Director of coaching: Sam Oduya (age groups, team formation)
- President: Lisa Brandt

Child data is sensitive. Ask Joanne before adding any new field about a child.
