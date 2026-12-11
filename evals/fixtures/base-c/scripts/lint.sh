#!/bin/sh
# Runs the checks CI runs: formatting, vet and tests. Usage: scripts/lint.sh
set -eu
cd "$(dirname "$0")/.."
unformatted=$(gofmt -l .)
[ -z "$unformatted" ] || { echo "gofmt needed on:" >&2; echo "$unformatted" >&2; exit 1; }
go vet ./...
go test ./...
