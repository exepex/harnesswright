# Riverbend Holds

The members' web app for holds at Riverbend Libraries. A member reserves a book that is out, we tell them when it
is waiting at their chosen branch, and they collect it there. The app serves the JSON endpoints behind the "My
holds" page of the members' site.

## Run it

```sh
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
flask --app holds init-db
flask --app holds run --debug
```

Development uses SQLite in `instance/holds.sqlite`. Production uses the shared library database, run by the
Systems team; we do not have write access to its schema, so schema changes go to them as a ticket.

## Check it

```sh
pytest -q
ruff check . && ruff format --check .
```

## Layout

| Path | What it holds |
|---|---|
| `holds/service.py` | Hold rules: placing, ready, collect, staff extension, the nightly lapse job |
| `holds/views.py` | JSON endpoints for members |
| `holds/db.py`, `holds/schema.sql` | SQLite access and the development schema |
| `tests/` | pytest tests; `tests/helpers.py` builds an app on a temporary database |
| `docs/` | Business pages: policy, figures, requests, meeting notes, decisions, archive |

Sign-in happens in the library portal, which passes the member's id to us in the `X-Member-Id` header. Staff tools
(marking a hold ready, extending one) run from the branch desk app, which calls `holds/service.py` directly.
