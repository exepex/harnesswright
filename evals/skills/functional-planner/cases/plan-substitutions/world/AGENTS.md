# Notes for coding agents

## Commands

- Install: `pip install -r requirements.txt`
- Run locally: `flask --app app run --debug` (uses SQLite at `instance/dev.db`)
- Tests: `pytest -q`
- Lint: `ruff check app tests` and `ruff format app tests`

## Layout

- `app/models.py` SQLAlchemy models. Changing a model needs an Alembic migration (`flask db migrate`).
- `app/orders.py` order placement and status changes.
- `app/picking.py` the picking screen logic used by store staff.
- `app/catalog.py` product lookup and stock levels (synced nightly from the POS).
- `app/notify.py` email and SMS sending. All customer messages go through here.
- `docs/` business documents. Product briefs in `docs/product/`, policies in `docs/policies/`.
- `plans/<feature-slug>/` plans for upcoming work. Make a new folder per feature.

## Code style

- Python 3.11, type hints on public functions, ruff defaults with line length 100.
- Keep Flask views thin; put logic in plain functions so it can be tested without a request.
- Money is stored in integer cents. Never use floats for prices.
- Tests go next to the feature they cover in `tests/test_<module>.py`.

## Ownership

- Product: Priya Natarajan (online ordering PM)
- Engineering: Tomás Ferreira (lead), Jun Park
- Store operations contact: Denise Hollis (Millbrook store manager)
- Member services: Aaron Blake

Do not edit `docs/policies/` without asking Priya; those are approved by the co-op board.
