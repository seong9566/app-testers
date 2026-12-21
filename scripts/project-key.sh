#!/usr/bin/env bash
# Prints the project key of SOURCE_REPO (owner/name): the name in upper case, every
# other character as _, e.g. S-Tec/stec_sentinel_aos -> STEC_SENTINEL_AOS. Per-project
# secrets and variables start with it (<KEY>_APP_FILES ...). Empty SOURCE_REPO, empty key.
set -euo pipefail
name="${SOURCE_REPO:-}"
name="${name##*/}"
[ -n "$name" ] || exit 0
key=$(printf '%s' "$name" | tr '[:lower:]' '[:upper:]' | tr -c 'A-Z0-9' '_')
# Secret names must not start with a digit or GITHUB_
case "$key" in [0-9]*|GITHUB_*) key="R_$key" ;; esac
echo "$key"
