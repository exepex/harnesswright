# Cyclo City membership service

The riders' membership service for Cyclo City bike share: rider accounts, membership plans (annual and monthly),
cancellations and the billing events sent to the payments service. The rider app calls it over HTTP.

Owned by the App team. Tech lead: Dario Fenwick.

`go run ./cmd/membership` listens on `:8080`, or on `MEMBERSHIP_ADDR`. `scripts/lint.sh` runs gofmt, go vet and
go test, as CI runs them. Needs Go 1.22 or later. No other dependencies: standard library only.
Commands, layout, people and sources are in `AGENTS.md`; business pages in `docs/`, the team's scripts in `scripts/`.

## API

| Method and path | What it does |
|---|---|
| `POST /v1/members` | Join: `{"id", "email", "plan", "promo_code"}`. Charges the first term. |
| `GET /v1/members/{id}` | Read one account. |
| `POST /v1/members/{id}/cancel` | Cancel. Refunds an annual term in its cooling-off period. |

Errors are JSON `{"error": "..."}` with 400, 404, 409 or 500.
