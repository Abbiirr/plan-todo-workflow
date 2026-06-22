#!/usr/bin/env sh
set -eu

PLUGIN_MODULE="${1:-}"
PROJECT_DIR="${2:-$(pwd)}"

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PLUGIN_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)

if [ -z "$PLUGIN_MODULE" ]; then
  PLUGIN_MODULE="$PLUGIN_ROOT/opencode/plan-todo-workflow.ts"
fi

PROJECT_DIR=$(CDPATH= cd -- "$PROJECT_DIR" && pwd)
CONFIG_DIR="$PROJECT_DIR/.opencode"
CONFIG_FILE="$CONFIG_DIR/opencode.json"
COMMAND_DIR="$CONFIG_DIR/commands"

mkdir -p "$CONFIG_DIR"
mkdir -p "$COMMAND_DIR"

python3 - "$CONFIG_FILE" "$PLUGIN_MODULE" <<'PY'
from __future__ import annotations

import json
import sys
from pathlib import Path

config_path = Path(sys.argv[1])
plugin_module = sys.argv[2]

if config_path.exists():
    payload = json.loads(config_path.read_text(encoding="utf-8"))
else:
    payload = {"$schema": "https://opencode.ai/config.json"}

plugins = payload.get("plugin", [])
if isinstance(plugins, str):
    plugins = [plugins]
if not isinstance(plugins, list):
    raise SystemExit("error: existing .opencode/opencode.json has non-list plugin field")

if plugin_module not in plugins:
    plugins.append(plugin_module)
payload["plugin"] = plugins

config_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
PY

echo "installed OpenCode project config: $CONFIG_FILE"
echo "plugin module: $PLUGIN_MODULE"

for command_file in "$PLUGIN_ROOT/.opencode/commands/"*.md; do
  cp "$command_file" "$COMMAND_DIR/"
done
echo "installed OpenCode command files: $COMMAND_DIR"
