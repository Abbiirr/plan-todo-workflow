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
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PLUGIN_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)
RUN_ID=$(python3 -c 'import uuid; print(uuid.uuid4())' 2>/dev/null || printf '%s-%s' "$(date +%Y%m%d%H%M%S)" "$$")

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
if [ -n "${PLANFLOW_PLUGIN_DIR:-}" ]; then
  PLUGIN_DIR="$PLANFLOW_PLUGIN_DIR"
elif [ -d "$PLUGIN_ROOT/plugins/plan-todo-workflow" ]; then
  PLUGIN_DIR="$PLUGIN_ROOT/plugins/plan-todo-workflow"
else
  PLUGIN_DIR="$PLUGIN_ROOT"
fi

planflow() {
  if [ -n "${PLANFLOW_HELPER:-}" ]; then
    "$PLANFLOW_HELPER" --root "$ROOT_DIR" "$@"
  elif [ -x "$PLUGIN_ROOT/bin/planflow" ]; then
    "$PLUGIN_ROOT/bin/planflow" --root "$ROOT_DIR" "$@"
  elif [ -f "$PLUGIN_ROOT/scripts/planflow.py" ]; then
    python3 "$PLUGIN_ROOT/scripts/planflow.py" --root "$ROOT_DIR" "$@"
  else
    echo "error: planflow helper not found under $PLUGIN_ROOT" >&2
    exit 1
  fi
}

run_checkpoint() {
  planflow checkpoint >/dev/null
}

utc_now() {
  date -u +"%Y-%m-%dT%H:%M:%SZ"
}

status_counts() {
  planflow status | awk '/todos:/ { print $2 " " $4; found = 1 } END { if (!found) print "0 0" }'
}

open_count() {
  counts=$(status_counts)
  echo "${counts##* }"
}

agent_command_line() {
  case "$AGENT" in
    codex)
      printf 'codex exec -C "%s" --skip-git-repo-check %s' "$ROOT_DIR" "${PLANFLOW_CODEX_FLAGS:-}"
      ;;
    puku)
      printf 'puku-cli --plugin-dir "%s" -p /plan-todo-implement %s' "$PLUGIN_DIR" "${PLANFLOW_PUKU_FLAGS:-}"
      ;;
    opencode)
      if [ -n "${PLANFLOW_OPENCODE_MODEL:-}" ]; then
        printf 'opencode run --dir "%s" --model %s --command implement' "$ROOT_DIR" "$PLANFLOW_OPENCODE_MODEL"
      else
        printf 'opencode run --dir "%s" --command implement' "$ROOT_DIR"
      fi
      ;;
  esac
}

resume_flags_used() {
  case " $1 " in
    *" --continue "*|*" --session "*|*" resume "*) echo "true" ;;
    *) echo "false" ;;
  esac
}

runlog_with_prompt() {
  prompt_for_log=$1
  shift
  had_prompt=0
  old_prompt=""
  if [ "${PLANFLOW_PROMPT+x}" = "x" ]; then
    had_prompt=1
    old_prompt=$PLANFLOW_PROMPT
  fi
  PLANFLOW_PROMPT=$prompt_for_log
  export PLANFLOW_PROMPT
  planflow "$@"
  if [ "$had_prompt" -eq 1 ]; then
    PLANFLOW_PROMPT=$old_prompt
    export PLANFLOW_PROMPT
  else
    unset PLANFLOW_PROMPT
  fi
}

runlog_summary() {
  planflow runlog-summary --run-id "$RUN_ID" --agent "$AGENT" --reason "$1"
}

prompt_text() {
  if [ -n "${PLANFLOW_HELPER:-}" ]; then
    planflow_for_prompt="$PLANFLOW_HELPER --root \"$ROOT_DIR\""
  elif [ -x "$PLUGIN_ROOT/bin/planflow" ]; then
    planflow_for_prompt="$PLUGIN_ROOT/bin/planflow --root \"$ROOT_DIR\""
  else
    planflow_for_prompt="python3 \"$PLUGIN_ROOT/scripts/planflow.py\" --root \"$ROOT_DIR\""
  fi
  cat <<PROMPT
Read .planflow/HANDOFF.md first.
Continue the Plan Todo Workflow implement loop.
Complete at most one unchecked TODO item.
Run the TESTING.md gate for that item.
Mark the TODO complete only after verification passes.
Rewrite temp-research/context-summary.md for the next open TODO.
Run the planflow helper with the workflow root before ending:
  $planflow_for_prompt checkpoint
Do not use /compact.
End after one completed task, one proven blocker, or no open TODO remains.
PROMPT
}

iteration=1
while [ "$iteration" -le "$MAX_ITERATIONS" ]; do
  run_checkpoint
  counts_before=$(status_counts)
  total_before=${counts_before%% *}
  remaining=${counts_before##* }
  if [ "${remaining:-0}" = "0" ]; then
    echo "planflow-loop: no open TODO items remain"
    runlog_summary "complete"
    exit 0
  fi

  echo "planflow-loop: iteration $iteration/$MAX_ITERATIONS with $remaining open TODO item(s)"
  prompt=$(prompt_text)
  command_line=$(agent_command_line)
  resume_used=$(resume_flags_used "$command_line")
  started_at=$(utc_now)

  set +e
  case "$AGENT" in
    codex)
      # shellcheck disable=SC2086
      codex exec -C "$ROOT_DIR" --skip-git-repo-check ${PLANFLOW_CODEX_FLAGS:-} "$prompt"
      ;;
    puku)
      # shellcheck disable=SC2086
      puku-cli --plugin-dir "$PLUGIN_DIR" -p "/plan-todo-implement
$prompt" ${PLANFLOW_PUKU_FLAGS:-}
      ;;
    opencode)
      if [ -n "${PLANFLOW_OPENCODE_MODEL:-}" ]; then
        opencode run --dir "$ROOT_DIR" --model "$PLANFLOW_OPENCODE_MODEL" --command implement "$prompt"
      else
        opencode run --dir "$ROOT_DIR" --command implement "$prompt"
      fi
      ;;
    *)
      echo "error: unsupported agent: $AGENT" >&2
      exit 2
      ;;
  esac
  exit_code=$?
  set -e

  ended_at=$(utc_now)
  counts_after=$(status_counts)
  total_after=${counts_after%% *}
  open_after=${counts_after##* }
  runlog_with_prompt "$prompt" runlog-append \
    --run-id "$RUN_ID" \
    --agent "$AGENT" \
    --iteration "$iteration" \
    --started-at "$started_at" \
    --ended-at "$ended_at" \
    --exit-code "$exit_code" \
    --total-before "$total_before" \
    --open-before "$remaining" \
    --total-after "$total_after" \
    --open-after "$open_after" \
    --command-line "$command_line" \
    --resume-flags-used "$resume_used"

  if [ "$exit_code" -ne 0 ]; then
    runlog_summary "failed"
    exit "$exit_code"
  fi

  iteration=$((iteration + 1))
done

echo "planflow-loop: reached max iterations ($MAX_ITERATIONS)"
runlog_summary "max-iterations"
