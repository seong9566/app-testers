#!/usr/bin/env bash
# Writes the project's optional test account and agent brief from secrets.
set +x
set -uo pipefail
[ -n "${TEST_ACCOUNT:-}${PROJECT_BRIEF:-}" ] || exit 0

umask 077
mkdir -p briefs || exit 1
if [ -n "${TEST_ACCOUNT:-}" ]; then
  printf '# Test account\n\n%s\n' "$TEST_ACCOUNT" > briefs/test-account.md || exit 1
fi
if [ -n "${PROJECT_BRIEF:-}" ]; then
  printf '%s\n' "$PROJECT_BRIEF" > briefs/project.md || exit 1
  printf 'brief=briefs/project.md\n' >> "$GITHUB_OUTPUT" || exit 1
fi
