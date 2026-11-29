#!/bin/sh
set -eu

file_path="$(python3 -c 'import json, sys; print(json.load(sys.stdin).get("file_path", ""))')"
case "$file_path" in
  *.py) ;;
  *) exit 0 ;;
esac

uv run ruff check .
uv run ruff format --check .
uv run pyright
