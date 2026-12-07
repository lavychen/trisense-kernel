#!/bin/sh
set -eu
# Works both in the repository and in the delivered packages directory.
exec python3 "$(dirname "$(readlink -f "$0")")/../packaging/lifecycle.py" install "$@"
