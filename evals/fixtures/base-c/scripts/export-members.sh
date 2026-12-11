#!/bin/sh
# Exports membership changes from the reporting replica as CSV, for the monthly figures in docs/stats/.
# Usage: scripts/export-members.sh FROM TO > out.csv   (dates as YYYY-MM-DD)
# Needs REPORTING_DSN; ask Data (Priya Raman) for read access. Never point it at the primary database.
set -eu
[ $# -eq 2 ] || { echo "usage: $0 FROM TO" >&2; exit 2; }
: "${REPORTING_DSN:?set REPORTING_DSN to the reporting replica}"
psql "$REPORTING_DSN" --csv -v from="$1" -v to="$2" <<'SQL'
SELECT account_id, plan, event, occurred_at::date AS day
FROM membership_events
WHERE occurred_at >= :'from' AND occurred_at < :'to'
ORDER BY occurred_at;
SQL
