# Northvale Youth Soccer — league systems

Internal tools for Northvale Youth Soccer Association (NYSA), a volunteer-run non-profit with about
2,300 players aged 5–16 across spring and fall seasons.

Today the website takes a basic interest form; registration itself is done through a paper/PDF form and a
spreadsheet kept by the registrar. This repo holds the small Go service that imports the spreadsheet,
works out fees, and prints team rosters.

## Build

```bash
go build ./...
go test ./...
go run ./cmd/leagued -import registrations.csv
```

## Who to ask

Volunteers. See AGENTS.md for owners. Slack workspace: nysa-volunteers, channel #tech.
