#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
exec runtime/venv/bin/python app.py
