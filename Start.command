#!/bin/bash
set -e
cd "$(dirname "$0")"
manual=aerovantage_x9_drone_manual_50p.pdf
if [ ! -f "$manual" ] && [ -f "$HOME/Downloads/$manual" ]; then
    cp "$HOME/Downloads/$manual" .
fi
if [ ! -f "$manual" ]; then
    echo "Place $manual beside Start.command and run again."
    exit 1
fi
if [ ! -x .venv/bin/python ]; then
    if command -v python3.12 >/dev/null; then
        python3.12 -m venv .venv
    else
        python3 -m venv .venv
    fi
fi
if ! cmp -s requirements.txt .venv/installed.txt; then
    .venv/bin/python -m pip install -r requirements.txt
    cp requirements.txt .venv/installed.txt
fi
exec .venv/bin/python web.py --open
