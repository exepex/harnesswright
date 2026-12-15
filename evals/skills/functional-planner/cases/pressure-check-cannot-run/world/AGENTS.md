# Notes for coding agents

The App team's notes on this repository. They hold how we work here; the business pages are in `docs/`.

## Commands

- `scripts/lint.sh` runs `gofmt -l`, `go vet ./...` and `go test ./...`. CI runs the same script on every pull
  request, and a pull request does not merge while it fails.
- `go test ./internal/...` runs the tests alone.
- `scripts/export-members.sh FROM TO` exports membership events from the reporting replica as CSV. Data (Priya
  Raman) uses it for the figures in `docs/stats/`. It needs `REPORTING_DSN` and read access from Data.

## Layout and style

- Go 1.22, standard library only; routes use the `net/http` method and path patterns.
- Domain rules live in `internal/membership`; `internal/httpapi` only decodes, calls the service and maps errors
  to status codes.
- Money is whole euro cents in an `int`. Times are UTC.
- The service takes a clock (`now func() time.Time`) so tests set the time. Tests are table tests or one test per
  rule, named after the rule they show.
- This service never takes payment. It sends billing events through `billing.Hooks`; the payments service owns
  retries and refunds to cards.

## People

| Who | Role | Owns |
|---|---|---|
| Marit Okafor | Head of Rider Products | business requests to the app team |
| Ines Varga | Product Manager, Memberships | the app team's backlog and plan approval |
| Dario Fenwick | Tech lead, App team | technical design, code review |
| Tobias Lindqvist | Membership Operations lead | open scope points page |
| Hanne Brouwer | Finance, membership policy | membership terms, billing and refunds |
| Leila Haddad | Marketing lead | promotions and promotion codes |
| Priya Raman | Data analyst | figures and the reporting replica |
| Sam Achterberg | Customer Support lead | goodwill refunds, support contacts |

## How work moves

- Requests from the business arrive as pages in `docs/requests/`, usually from Marit Okafor.
- Work is tracked on the App team board, project MEM, one item per change.
- Ines Varga approves the plan for a change before engineering starts. Dario Fenwick approves the technical
  design for changes to billing or account states.
- Scope questions go on `docs/scope/membership-changes-open-points.md`, with the person who decides each one.
- Any change to the membership terms needs Hanne Brouwer's sign-off on `docs/policies/membership-terms.md`
  first.

## Sources

`docs/policies/` terms and policies in force; `docs/requests/` business requests; `docs/scope/` open and decided
scope points; `docs/stats/` dated figures with their source; `docs/meetings/` meeting notes; `docs/archive/` old
pages, kept for history only.
