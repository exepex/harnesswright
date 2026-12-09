# Harvest Basket — online ordering

Web ordering for the Harvest Basket Food Co-op (3 stores: Millbrook, Riverside, Eastgate).
Members order groceries online for in-store pickup or local delivery. Store staff pick orders
from the picking screen on the handheld scanners.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
flask --app app run --debug
```

Run tests with `pytest`.

## Layout

- `app/` Flask application (orders, catalog, picking)
- `tests/` pytest suite
- `docs/` product, policy and operations documents
- `plans/` feature plans, one folder per feature

Questions: #online-ordering on Slack, or ask Priya (product) or Tomás (engineering).
