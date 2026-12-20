#!/usr/bin/env bash
# Run from an extracted copy on Linux. No credentials are written to disk.
set -euo pipefail
cd -- "$(dirname -- "$0")"
case "$#" in
    0) set -- app.py ;;
    1)
        case "$1" in
            --verify) set -- verify_insert.py --submit-sample ;;
            --test) set -- -m unittest -q ;;
            *) echo 'Usage: bash run.sh [--test | --verify]' >&2; exit 2 ;;
        esac ;;
    *) echo 'Usage: bash run.sh [--test | --verify]' >&2; exit 2 ;;
esac
if [[ ! -x .venv/bin/python || ! -f .venv/bin/pip ]]; then
    python3 -m venv .venv || {
        echo 'Install the Python venv package for your system, then try again.' >&2
        exit 1
    }
fi
if ! cmp -s requirements.txt .venv/installed-requirements.txt; then
    .venv/bin/python -m pip install --disable-pip-version-check -q -r requirements.txt
    cp requirements.txt .venv/installed-requirements.txt
fi
exec .venv/bin/python "$@"
