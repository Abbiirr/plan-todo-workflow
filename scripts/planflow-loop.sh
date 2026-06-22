#!/usr/bin/env sh
set -eu

usage() {
  cat <<'USAGE'
Usage:
  scripts/planflow-loop.sh --agent <codex|puku|opencode> [--root DIR] [--max-iterations N]

Runs one fresh agent process per iteration. This is the token-saving automation
path: each iteration reloads only .planflow/HANDOFF.md instead of carrying the
previous transcript forward.

Environment overrides:
  PLANFLOW_PLUGIN_DIR   Plugin dir for Puku. Defaults to <repo>/plugins/plan-todo-workflow.
  PLANFLOW_CODEX_FLAGS  Extra flags for codex exec.
  PLANFLOW_PUKU_FLAGS   Extra flags for puku-cli -p.
  PLANFLOW_OPENCODE_MODEL  OpenCode model, when needed.
USAGE
}

ROOT_DIR=$(pwd)
AGENT=""
MAX_ITERATIONS=10

while [ "$#" -gt 0 ]; do
  case "$1" in
    --agent)
      AGENT="${2:-}"
      shift 2
      ;;
    --root)
      ROOT_DIR="${2:-}"
      shift 2
      ;;
    --max-iterations)
      MAX_ITERATIONS="${2:-}"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "error: unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [ -z "$AGENT" ]; then
  echo "error: --agent is required" >&2
  usage >&2
  exit 2
fi

ROOT_DIR=$(cd "$ROOT_DIR" && pwd)
PLUGIN_DIR="${PLANFLOW_PLUGIN_DIR:-$ROOT_DIR/plugins/plan-todo-workflow}"

run_checkpoint() {
  "$ROOT_DIR/bin/planflow" --root "$ROOT_DIR" checkpoint >/dev/null
}

open_count() {
  "$ROOT_DIR/bin/planflow" --root "$ROOT_DIR" status \
    | awk '/todos:/ { print $4 }'
}

prompt_text() {
  cat <<'PROMPT'
Read .planflow/HANDOFF.md first.
Continue the Plan Todo Workflow implement loop.
Complete at most one unchecked TODO item.
Run the TESTING.md gate for that item.
Mark the TODO complete only after verification passes.
Rewrite temp-research/context-summary.md for the next open TODO.
Run ./bin/planflow checkpoint before ending.
Do not use /compact.
End after one completed task, one proven blocker, or no open TODO remains.
PROMPT
}

iteration=1
while [ "$iteration" -le "$MAX_ITERATIONS" ]; do
  run_checkpoint
  remaining=$(open_count)
  if [ "${remaining:-0}" = "0" ]; then
    echo "planflow-loop: no open TODO items remain"
    exit 0
  fi

  echo "planflow-loop: iteration $iteration/$MAX_ITERATIONS with $remaining open TODO item(s)"

  case "$AGENT" in
    codex)
      # shellcheck disable=SC2086
      codex exec -C "$ROOT_DIR" --skip-git-repo-check ${PLANFLOW_CODEX_FLAGS:-} "$(prompt_text)"
      ;;
    puku)
      # shellcheck disable=SC2086
      puku-cli --plugin-dir "$PLUGIN_DIR" -p "/plan-todo:implement
$(prompt_text)" ${PLANFLOW_PUKU_FLAGS:-}
      ;;
    opencode)
      if [ -n "${PLANFLOW_OPENCODE_MODEL:-}" ]; then
        opencode run --dir "$ROOT_DIR" --model "$PLANFLOW_OPENCODE_MODEL" --command implement "$(prompt_text)"
      else
        opencode run --dir "$ROOT_DIR" --command implement "$(prompt_text)"
      fi
      ;;
    *)
      echo "error: unsupported agent: $AGENT" >&2
      exit 2
      ;;
  esac

  iteration=$((iteration + 1))
done

echo "planflow-loop: reached max iterations ($MAX_ITERATIONS)"
