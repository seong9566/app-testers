#!/usr/bin/env bash
# Checks reachability of the project server without logging the PROBE URL.
set +x
set -uo pipefail
[ -n "${PROBE:-}" ] || exit 0

if ! curl -q -s -o /dev/null --connect-timeout 10 --max-time 15 --retry "${PROBE_RETRY:-3}" \
    --retry-delay 3 --retry-all-errors -w 'App server: HTTP %{http_code}\n' -- "$PROBE" 2>/dev/null; then
  echo "::error::The app's server is out of reach from this runner"
  exit 1
fi
