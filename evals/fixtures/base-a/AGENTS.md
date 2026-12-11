# Notes for coding agents

Team: Digital Services, Riverbend Libraries. This repository is the members' holds app. Read `README.md` for how to
run and check it.

## People

| Role | Person | Reach them |
|---|---|---|
| Product owner | Priya Castellanos | `#digital-holds` channel, or the request page in `docs/` |
| Engineering lead | Tomasz Brennan | `#digital-holds`, code review on pull requests |
| Holds policy owner | Margaret Okonjo, Head of Member Services | through Priya |
| Branch operations | Dev Raman, Branch Operations Manager | through Priya |
| Production database | Systems team | ticket in the Systems queue |

## Business questions

Priya Castellanos owns the product and answers business questions. Ask her in `#digital-holds`; she replies within
two working days. Questions about the holds policy itself (pickup days, lapses, limits) she takes to Margaret
Okonjo, who owns the policy. Write the answer, with its date and who gave it, into the request page or meeting
notes in `docs/`, so the next person finds it there.

## Where work goes

- Business requests arrive as pages in `docs/` named `request-*.md`, written by Priya.
- Plans for a request go in a pull request before any code. Priya Castellanos and Tomasz Brennan approve plans
  before engineering starts. A plan that changes the holds policy also needs Margaret Okonjo's sign-off, which
  Priya gets.
- Code goes in small pull requests to `main`. Tomasz or another engineer reviews; Tomasz merges.
- Changes to the production schema go to the Systems team as a ticket, linked from the pull request.

## Sources

- `docs/` holds the business pages: the holds policy, the current figures, requests, meeting notes, decisions and
  an archive of old pages. Each page has an owner and a date; trust the newest dated page.
- The library management system (LMS) monthly circulation report is the source for hold and lapse counts.
  Priya has access; we do not.
- Branch call logs are tallied monthly by the Contact Centre lead, Aisha Lindqvist.

## Code style

- Python 3.12, Flask, pytest. `ruff` formats and lints; line length 100.
- Hold rules and their numbers live in `holds/service.py` as named constants that match `docs/holds-policy.md`.
- Dates are `datetime.date`, stored as ISO strings. Service functions take `today=` so tests can fix the date.
- Tests build a fresh app with `tests/helpers.make_app(tmp_path)`.
