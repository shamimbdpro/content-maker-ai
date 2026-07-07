#!/bin/bash
set -e
cd "$(dirname "$0")"
ROOT="$(cd .. && pwd)"

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi

.venv/bin/python -m pip install -q -r requirements.txt
.venv/bin/python -m pip install -q -e "$ROOT"

exec .venv/bin/python run.py
