#!/usr/bin/env bash
# Unpacks the project's APP_FILES secret into the app folder before building.
# Usage: bash scripts/build/app-files.sh <app dir>
set +x
set -uo pipefail
[ -n "${APP_FILES:-}" ] || exit 0

umask 077
archive=$(mktemp) || exit 1
trap 'rm -f -- "$archive"' EXIT

# Read literal member paths, including names tar may escape when listing.
python3 - "$archive" "$1" 2>/dev/null <<'PY'
import base64
import os
import sys
import tarfile
from pathlib import Path, PurePosixPath

archive, app = sys.argv[1:]
# The workflow passes the app folder relative to the runner's workspace (src/<app_dir>):
# none of its parts may be .. or a link out of the checkout.
if not Path(app).is_absolute() and (
        ".." in PurePosixPath(app).parts or any(p.is_symlink() for p in [Path(app), *Path(app).parents])):
    sys.exit(2)
with open(archive, "wb") as output:
    output.write(base64.b64decode("".join(os.environ["APP_FILES"].split()), validate=True))

with tarfile.open(archive, "r:gz") as bundle:
    for member in bundle:
        path = PurePosixPath(member.name)
        if path.is_absolute() or ".." in path.parts or not (member.isfile() or member.isdir()):
            sys.exit(2)
        dest = Path(app)
        for part in path.parts:
            dest = dest / part
            if dest.is_symlink():
                sys.exit(2)
PY
case $? in
  0) ;;
  2) echo '::error::APP_FILES has a path outside the app folder'; exit 1 ;;
  *) echo '::error::APP_FILES is not a base64 tar.gz'; exit 1 ;;
esac

if ! tar tzf - < "$archive" >/dev/null 2>&1; then
  echo '::error::APP_FILES is not a base64 tar.gz'
  exit 1
fi
if ! tar xzf - -C "$1" < "$archive" >/dev/null 2>&1; then
  echo '::error::APP_FILES could not be unpacked into the app folder'
  exit 1
fi
