#!/usr/bin/env sh
set -eu

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
DIST_DIR="$ROOT_DIR/plugins/plan-todo-workflow"

mkdir -p "$DIST_DIR"

copy_path() {
  src="$1"
  rm -rf "$DIST_DIR/$src"
  cp -a "$ROOT_DIR/$src" "$DIST_DIR/$src"
}

copy_path ".codex-plugin"
copy_path ".claude-plugin"
copy_path ".puku-plugin"
copy_path "skills"
copy_path "commands"
copy_path "scripts"
copy_path "bin"
copy_path "opencode"
rm -rf "$DIST_DIR/.opencode"
mkdir -p "$DIST_DIR/.opencode"
cp -a "$ROOT_DIR/.opencode/opencode.json" "$DIST_DIR/.opencode/opencode.json"
cp -a "$ROOT_DIR/.opencode/commands" "$DIST_DIR/.opencode/commands"
cp -a "$ROOT_DIR/package.json" "$DIST_DIR/package.json"
cp -a "$ROOT_DIR/README.md" "$DIST_DIR/README.md"

rm -f "$DIST_DIR/.claude-plugin/marketplace.json"
rm -f "$DIST_DIR/.puku-plugin/marketplace.json"
rm -f "$DIST_DIR/scripts/sync-plugin-copy.sh"
rm -f "$DIST_DIR/scripts/validate-package.py"
find "$DIST_DIR" -type d -name "__pycache__" -prune -exec rm -rf {} +
find "$DIST_DIR" -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete

echo "synced $DIST_DIR"
