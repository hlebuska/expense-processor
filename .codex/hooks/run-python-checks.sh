#!/bin/sh
set -eu

hook_input="$(cat)"
if ! printf '%s' "$hook_input" | python3 -c '
import json
import re
import sys

event = json.load(sys.stdin)
command = event.get("tool_input", {}).get("command", "")
paths = re.findall(r"^\*\*\* (?:Update|Add|Delete) File: (.+)$", command, re.MULTILINE)
paths += re.findall(r"^\+\+\+ b/(.+)$", command, re.MULTILINE)
sys.exit(0 if any(path.endswith(".py") for path in paths) else 1)
'; then
  exit 0
fi

uv run ruff check .
uv run ruff format --check .
uv run pyright
