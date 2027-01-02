#!/usr/bin/env bash
# Fixtures from the JavaScript rules in index.html, then the C# rules against them. Usage: ./run.sh [runs per party size=6] [seed=20261220]
set -euo pipefail
cd "$(dirname "$0")"
out="$(mktemp -d)"
trap 'rm -rf "$out"' EXIT
node make_fixtures.js "$out" "${1:-6}" "${2:-20261220}"
dotnet run -c Release -- "$out"
