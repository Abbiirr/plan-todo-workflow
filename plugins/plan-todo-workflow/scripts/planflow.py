#!/usr/bin/env python3
"""Shared PLAN.md/TODO.md/TESTING.md workflow helper."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from dataclasses import dataclass
from pathlib import Path


WORKFLOW_FILES = ("PLAN.md", "TODO.md", "TESTING.md")
RESEARCH_DIR = "temp-research"
PLANFLOW_DIR = ".planflow"
RUNLOG_NAME = "RUNLOG.jsonl"
CHECKBOX_RE = re.compile(r"^(?P<indent>\s*)[-*]\s+\[(?P<mark>[ xX])\]\s+(?P<body>.+?)\s*$")
PLAN_REF_RE = re.compile(r"\bPLAN\.md(?:#[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]+)?\b")


@dataclass(frozen=True)
class TodoItem:
    line: int
    checked: bool
    body: str


def root_path() -> Path:
    return Path(os.environ.get("PLANFLOW_ROOT", os.getcwd())).resolve()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def write_if_missing(path: Path, content: str) -> bool:
    if path.exists():
        return False
    path.write_text(content, encoding="utf-8")
    return True


def parse_todos(todo_text: str) -> list[TodoItem]:
    items: list[TodoItem] = []
    for index, line in enumerate(todo_text.splitlines(), start=1):
        match = CHECKBOX_RE.match(line)
        if match:
            items.append(
                TodoItem(
                    line=index,
                    checked=match.group("mark").lower() == "x",
                    body=match.group("body"),
                )
            )
    return items


def todo_counts(root: Path) -> tuple[int, int]:
    todos = parse_todos(read_text(root / "TODO.md"))
    open_items = [item for item in todos if not item.checked]
    return len(todos), len(open_items)


def estimate_tokens(char_count: int) -> int:
    if char_count <= 0:
        return 0
    return math.ceil(char_count / 4)


def text_metrics(text: str) -> dict[str, int | str]:
    payload = text.encode("utf-8")
    return {
        "chars": len(text),
        "bytes": len(payload),
        "token_estimate": estimate_tokens(len(text)),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def file_metrics(path: Path) -> dict[str, int]:
    if not path.exists():
        return {"chars": 0, "bytes": 0, "token_estimate": 0}
    data = path.read_bytes()
    text = data.decode("utf-8", errors="replace")
    return {
        "chars": len(text),
        "bytes": len(data),
        "token_estimate": estimate_tokens(len(text)),
    }


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def int_env(name: str) -> int | None:
    value = os.environ.get(name)
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def runlog_path(root: Path) -> Path:
    return root / PLANFLOW_DIR / RUNLOG_NAME


def read_runlog_entries(root: Path, run_id: str) -> list[dict]:
    path = runlog_path(root)
    if not path.exists():
        return []
    entries: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if entry.get("run_id") == run_id:
            entries.append(entry)
    return entries


def append_runlog_entry(root: Path, entry: dict) -> Path:
    path = runlog_path(root)
    path.parent.mkdir(exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        json.dump(entry, handle, sort_keys=True, separators=(",", ":"))
        handle.write("\n")
    return path


def parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def plan_template() -> str:
    return """# Plan

## Goal

Describe the outcome the agent should deliver.

## Context And References

- Add source links, repo paths, API docs, logs, screenshots, or decisions that informed this plan.

## Approach

1. Describe the implementation strategy.
2. Identify the modules or files likely to change.
3. Note compatibility requirements and non-goals.

## Risks And Decisions

- Record assumptions, tradeoffs, and known hazards.
"""


def todo_template() -> str:
    return """# Todo

- [ ] Define the first concrete task. Reference: PLAN.md#approach. Gate: TESTING.md#task-1.
"""


def testing_template() -> str:
    return """# Testing

## Task 1

Criteria:

- The expected behavior is documented.
- Relevant automated or manual verification is listed.

Closing gate:

```bash
# Replace with the command that proves the task is done.
```
"""


def research_templates(root: Path) -> dict[str, str]:
    return {
        "README.md": f"""# Temporary Research

This folder stores durable research context for the PLAN/TODO/TESTING workflow in `{root}`.

Use it for findings, evidence, search logs, assumptions, decisions, and context summaries that may be useful later. Keep private chain-of-thought out of this folder; write concise rationale and evidence instead.

Suggested lifecycle:

1. Create or refresh research notes during `research` mode.
2. Refer back to these files during `implement` mode.
3. Delete or archive this folder after the work is complete if the context is no longer useful.
""",
        "research-log.md": """# Research Log

## Current Objective

- Record the feature, bug, or task being researched.

## Findings

- Add code paths, docs, APIs, logs, traces, commands, screenshots, and other evidence.

## Decisions

- Record decisions made from the research and link them back to PLAN.md when they become durable.
""",
        "assumptions.md": """# Assumptions And Open Questions

## Assumptions

- List assumptions that need to stay visible during implementation.

## Open Questions

- List unknowns, blockers, and follow-up checks.
""",
        "web-searches.md": """# Web Searches And External References

## Searches

- Record search query, date, source URL, and short relevance note.

## References

- Add external docs, issues, API pages, changelogs, or examples.
""",
        "context-summary.md": """# Context Summary

Summarize the research in compact form so future agent turns can reload context without reading every raw note.

## Next Implementation Target

- TODO item:
- PLAN.md reference:
- TESTING.md gate:

## Implementation Notes

- Files likely to change:
- Constraints:
- Verification:
""",
    }


def command_setup(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    created = []
    templates = {
        "PLAN.md": plan_template(),
        "TODO.md": todo_template(),
        "TESTING.md": testing_template(),
    }
    for filename, content in templates.items():
        if write_if_missing(root / filename, content):
            created.append(filename)
    if created:
        print("created: " + ", ".join(created))
    else:
        print("workflow files already exist")
    return command_status(args)


def ensure_workflow_files(root: Path) -> list[str]:
    root.mkdir(parents=True, exist_ok=True)
    created = []
    templates = {
        "PLAN.md": plan_template(),
        "TODO.md": todo_template(),
        "TESTING.md": testing_template(),
    }
    for filename, content in templates.items():
        if write_if_missing(root / filename, content):
            created.append(filename)
    return created


def ensure_research_context(root: Path) -> list[str]:
    research_dir = root / RESEARCH_DIR
    research_dir.mkdir(exist_ok=True)
    created = []
    for filename, content in research_templates(root).items():
        if write_if_missing(research_dir / filename, content):
            created.append(filename)
    return created


def first_heading_or_placeholder(text: str, placeholder: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            return stripped
    return placeholder


def clipped(text: str, max_chars: int) -> str:
    stripped = text.strip()
    if len(stripped) <= max_chars:
        return stripped
    return stripped[:max_chars].rstrip() + "\n\n[clipped]"


def command_checkpoint(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    ensure_research_context(root)
    planflow_dir = root / PLANFLOW_DIR
    planflow_dir.mkdir(exist_ok=True)

    todos = parse_todos(read_text(root / "TODO.md"))
    open_items = [item for item in todos if not item.checked]
    next_item = (
        f"TODO.md line {open_items[0].line}: {open_items[0].body}"
        if open_items
        else "No open TODO item found."
    )

    plan_text = read_text(root / "PLAN.md")
    testing_text = read_text(root / "TESTING.md")
    context_summary = read_text(root / RESEARCH_DIR / "context-summary.md")
    assumptions = read_text(root / RESEARCH_DIR / "assumptions.md")

    handoff = f"""# Planflow Handoff

This file is a compact reload point for the next sequential loop worker.

## Fresh Context Prompt

Continue this PLAN/TODO/TESTING workflow from this handoff. Read this file first. Only open `PLAN.md`, `TODO.md`, `TESTING.md`, or `temp-research/` files when the handoff is not enough. Preserve the next task and verification gate. Do not summarize the old transcript.

## Workflow Root

`{root}`

## Plan Snapshot

{first_heading_or_placeholder(plan_text, "No PLAN.md content found.")}

## Next Open TODO

{next_item}

## Testing Gate Snapshot

{clipped(testing_text, 1600) or "No TESTING.md content found."}

## Research Context Summary

{clipped(context_summary, 2400) or "No temp-research/context-summary.md content found."}

## Assumptions And Open Questions

{clipped(assumptions, 1200) or "No temp-research/assumptions.md content found."}

## Sequential Loop Continuation

The normal unattended path is `planflow-loop`, which starts a fresh worker for each TODO item:

```bash
/path/to/plan-todo-workflow/scripts/planflow-loop.sh --root "{root}" --agent codex --max-iterations 20
/path/to/plan-todo-workflow/scripts/planflow-loop.sh --root "{root}" --agent puku --max-iterations 20
/path/to/plan-todo-workflow/scripts/planflow-loop.sh --root "{root}" --agent opencode --max-iterations 20
```

Windows PowerShell:

```powershell
K:/path/to/plan-todo-workflow/scripts/planflow-loop.ps1 -Root "{root}" -Agent codex -MaxIterations 20
K:/path/to/plan-todo-workflow/scripts/planflow-loop.ps1 -Root "{root}" -Agent puku -MaxIterations 20
K:/path/to/plan-todo-workflow/scripts/planflow-loop.ps1 -Root "{root}" -Agent opencode -MaxIterations 20
```

Each worker should read `.planflow/HANDOFF.md` first, complete at most one TODO item, verify it, write a new checkpoint, and exit. The loop writes `.planflow/RUNLOG.jsonl` and prints closeout numbers when the workflow ends.

Manual fresh-worker examples, when not using the loop:

```bash
codex "Read .planflow/HANDOFF.md and continue with the next open task."
claude --plugin-dir /path/to/plan-todo-workflow/plugins/plan-todo-workflow "Read .planflow/HANDOFF.md and continue with /plan-todo-implement."
puku-cli --plugin-dir /path/to/plan-todo-workflow/plugins/plan-todo-workflow "Read .planflow/HANDOFF.md and continue with /plan-todo-implement."
```
"""
    handoff_path = planflow_dir / "HANDOFF.md"
    handoff_path.write_text(handoff, encoding="utf-8")
    print(f"checkpoint: {handoff_path}")
    print("fresh prompt: Read .planflow/HANDOFF.md and continue with the next open task.")
    return 0


def command_research(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    created_docs = ensure_workflow_files(root)
    created_research = ensure_research_context(root)

    if created_docs:
        print("created workflow files: " + ", ".join(created_docs))
    else:
        print("workflow files already exist")
    if created_research:
        print("created research files: " + ", ".join(created_research))
    else:
        print("research files already exist")
    print(f"research context: {root / RESEARCH_DIR}")
    return command_status(args)


def command_status(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    missing = [name for name in WORKFLOW_FILES if not (root / name).exists()]
    todos = parse_todos(read_text(root / "TODO.md"))
    open_items = [item for item in todos if not item.checked]
    print(f"root: {root}")
    print(f"files: {len(WORKFLOW_FILES) - len(missing)}/{len(WORKFLOW_FILES)} present")
    if missing:
        print("missing: " + ", ".join(missing))
    print(f"todos: {len(todos)} total, {len(open_items)} open")
    if open_items:
        item = open_items[0]
        print(f"next: line {item.line}: {item.body}")
    return 0


def token_payload() -> dict[str, int | str | None]:
    input_tokens = int_env("PLANFLOW_INPUT_TOKENS")
    output_tokens = int_env("PLANFLOW_OUTPUT_TOKENS")
    total_tokens = int_env("PLANFLOW_TOTAL_TOKENS")
    if total_tokens is None and input_tokens is not None and output_tokens is not None:
        total_tokens = input_tokens + output_tokens
    source = os.environ.get("PLANFLOW_TOKEN_SOURCE")
    if not source:
        source = "unavailable: agent CLI did not report token usage"
    return {
        "input": input_tokens,
        "output": output_tokens,
        "total": total_tokens,
        "source": source,
    }


def command_runlog_append(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    prompt = os.environ.get("PLANFLOW_PROMPT", "")
    handoff = file_metrics(root / PLANFLOW_DIR / "HANDOFF.md")
    context_summary = file_metrics(root / RESEARCH_DIR / "context-summary.md")
    tokens = token_payload()
    entry = {
        "schema_version": 1,
        "event": "worker",
        "run_id": args.run_id,
        "agent": args.agent,
        "workflow_root": str(root),
        "iteration": args.iteration,
        "started_at": args.started_at,
        "ended_at": args.ended_at,
        "exit_code": args.exit_code,
        "error": args.error or None,
        "command": args.command_line,
        "resume_flags_used": parse_bool(args.resume_flags_used),
        "todos": {
            "total_before": args.total_before,
            "open_before": args.open_before,
            "total_after": args.total_after,
            "open_after": args.open_after,
        },
        "prompt": text_metrics(prompt),
        "handoff": handoff,
        "context_summary": context_summary,
        "tracked_reload_token_estimate": (
            text_metrics(prompt)["token_estimate"]
            + handoff["token_estimate"]
            + context_summary["token_estimate"]
        ),
        "tokens": tokens,
    }
    path = append_runlog_entry(root, entry)
    print(f"runlog: {path}")
    return 0


def command_runlog_summary(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    entries = read_runlog_entries(root, args.run_id)
    workers = [entry for entry in entries if entry.get("event") == "worker"]
    current_total, current_open = todo_counts(root)
    handoff = file_metrics(root / PLANFLOW_DIR / "HANDOFF.md")
    context_summary = file_metrics(root / RESEARCH_DIR / "context-summary.md")
    first_worker = workers[0] if workers else None
    last_worker = workers[-1] if workers else None
    first_open = (
        first_worker.get("todos", {}).get("open_before")
        if first_worker
        else current_open
    )
    completed_workers = sum(1 for entry in workers if entry.get("exit_code") == 0)
    resume_flags_used = any(bool(entry.get("resume_flags_used")) for entry in workers)
    last_prompt = last_worker.get("prompt") if last_worker else None
    prompt_tokens = int(last_prompt.get("token_estimate", 0)) if last_prompt else 0
    tracked_reload = prompt_tokens + handoff["token_estimate"] + context_summary["token_estimate"]
    token_totals = [
        entry.get("tokens", {}).get("total")
        for entry in workers
        if isinstance(entry.get("tokens", {}).get("total"), int)
    ]
    actual_total_tokens = sum(token_totals) if token_totals else None
    token_source = (
        workers[-1].get("tokens", {}).get("source")
        if workers
        else "unavailable: no worker process launched"
    )
    summary = {
        "schema_version": 1,
        "event": "summary",
        "run_id": args.run_id,
        "agent": args.agent,
        "workflow_root": str(root),
        "ended_at": utc_now(),
        "reason": args.reason,
        "workers_launched": len(workers),
        "workers_completed": completed_workers,
        "todos": {
            "open_start": first_open,
            "open_final": current_open,
            "total_final": current_total,
        },
        "resume_flags_used": resume_flags_used,
        "last_prompt": last_prompt,
        "handoff": handoff,
        "context_summary": context_summary,
        "tracked_reload_token_estimate": tracked_reload,
        "tokens": {
            "actual_total": actual_total_tokens,
            "source": token_source,
        },
    }
    path = append_runlog_entry(root, summary)

    print("planflow-loop: run summary")
    print(f"  run id: {args.run_id}")
    print(f"  agent: {args.agent}")
    print(f"  root: {root}")
    print(f"  reason: {args.reason}")
    print(f"  workers launched: {len(workers)}")
    print(f"  workers completed: {completed_workers}")
    print(f"  todo progress: {first_open} open -> {current_open} open ({current_total} total)")
    print(f"  resume/session flags used: {'yes' if resume_flags_used else 'no'}")
    if last_prompt:
        print(
            "  last prompt: "
            f"{last_prompt['chars']} chars, {last_prompt['bytes']} bytes, "
            f"~{last_prompt['token_estimate']} tokens, sha256 {last_prompt['sha256']}"
        )
    else:
        print("  last prompt: n/a")
    print(
        "  handoff: "
        f"{handoff['chars']} chars, {handoff['bytes']} bytes, "
        f"~{handoff['token_estimate']} tokens"
    )
    print(
        "  context summary: "
        f"{context_summary['chars']} chars, {context_summary['bytes']} bytes, "
        f"~{context_summary['token_estimate']} tokens"
    )
    print(f"  tracked reload estimate: ~{tracked_reload} tokens")
    if actual_total_tokens is None:
        print(f"  actual tokens: unavailable ({token_source})")
    else:
        print(f"  actual tokens: {actual_total_tokens} ({token_source})")
    print(f"  run log: {path}")
    return 0


def command_validate(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    for filename in WORKFLOW_FILES:
        path = root / filename
        if not path.exists():
            errors.append(f"missing required file: {filename}")
        elif not read_text(path).strip():
            errors.append(f"empty required file: {filename}")

    todos = parse_todos(read_text(root / "TODO.md"))
    if not todos:
        errors.append("TODO.md must contain at least one checklist item")

    testing_text = read_text(root / "TESTING.md")
    for item in todos:
        if not PLAN_REF_RE.search(item.body):
            warnings.append(f"TODO.md line {item.line} has no PLAN.md reference")
        lowered = item.body.lower()
        if "testing.md" not in lowered and "gate:" not in lowered:
            warnings.append(f"TODO.md line {item.line} has no TESTING.md or Gate reference")

    if testing_text and "closing gate" not in testing_text.lower():
        warnings.append("TESTING.md should contain a closing gate section")

    for warning in warnings:
        print(f"warning: {warning}")
    for error in errors:
        print(f"error: {error}", file=sys.stderr)

    if errors:
        return 1
    print("validation: passed")
    return 0


def mode_prompt(mode: str) -> str:
    prompts = {
        "setup": """You are running Plan Todo Workflow setup mode.

Create or audit PLAN.md, TODO.md, and TESTING.md. Do not implement feature code.
Make missing workflow structure explicit, preserve existing content, and design the workflow for unattended sequential-loop execution.
Do not add git-write steps or staging/commit-state gates unless the user explicitly asks for git work. TODO items should be granular, ordered, and verifiable by the agent without user intervention unless a real external blocker exists.""",
        "research": """You are running Plan Todo Workflow research mode.

First run ./bin/planflow research. This creates or refreshes PLAN.md, TODO.md, TESTING.md, and temp-research/.

Research mode is the deep context-building phase. Read existing project files, inspect code, run safe diagnostic commands, and use web search when current external facts, APIs, docs, changelogs, or examples are needed.

Write durable research artifacts under temp-research/:
- research-log.md: findings, evidence, source links, commands run, and decisions.
- assumptions.md: assumptions, risks, unknowns, and open questions.
- web-searches.md: search queries, source URLs, dates, and relevance notes.
- context-summary.md: compact summary for future agent turns.

Then create or update PLAN.md, TODO.md, and TESTING.md from the research. TODO items should be granular, ordered for unattended sequential-loop execution, and verifiable by the agent without user intervention unless a real external blocker exists. Keep private chain-of-thought out of files; write concise rationale, evidence, and decisions instead.

Do not edit implementation code in research mode unless explicitly asked. Do not add git-write steps or staging/commit-state gates unless the user explicitly asks for git work. End by stating whether the plan is ready for implement mode.""",
        "implement": """You are running Plan Todo Workflow implement mode.

Read PLAN.md, TODO.md, and TESTING.md. Pick the next open checklist item unless one is specified.
Implement only that task, run its TESTING.md closing gate, and mark the TODO complete only after verification passes.
After the task passes, rewrite temp-research/context-summary.md for the next open TODO item and run ./bin/planflow checkpoint.
Do not run mutating git commands unless the user explicitly asks for git work. Do not use /compact as the default cleanup step because it burns tokens summarizing the old transcript.
Report changed files, exact test results, checkpoint path, and the next open task.""",
        "checkpoint": """You are running Plan Todo Workflow checkpoint mode.

Run ./bin/planflow checkpoint. This writes .planflow/HANDOFF.md as a minimal reload point for the next sequential loop worker.

After checkpointing, end cleanly so the outer loop can launch the next worker from .planflow/HANDOFF.md. Avoid /compact by default because summarizing the old transcript burns tokens.""",
    }
    return prompts[mode]


def command_prompt(args: argparse.Namespace) -> int:
    print(mode_prompt(args.mode))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        default=str(root_path()),
        help="Repository/workflow root. Defaults to PLANFLOW_ROOT or cwd.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    for name, func in (
        ("setup", command_setup),
        ("research", command_research),
        ("checkpoint", command_checkpoint),
        ("status", command_status),
        ("validate", command_validate),
    ):
        subparser = subparsers.add_parser(name)
        subparser.set_defaults(func=func)

    prompt_parser = subparsers.add_parser("prompt")
    prompt_parser.add_argument("mode", choices=("setup", "research", "implement", "checkpoint"))
    prompt_parser.set_defaults(func=command_prompt)

    runlog_append = subparsers.add_parser("runlog-append")
    runlog_append.add_argument("--run-id", required=True)
    runlog_append.add_argument("--agent", required=True)
    runlog_append.add_argument("--iteration", type=int, required=True)
    runlog_append.add_argument("--started-at", required=True)
    runlog_append.add_argument("--ended-at", required=True)
    runlog_append.add_argument("--exit-code", type=int, required=True)
    runlog_append.add_argument("--total-before", type=int, required=True)
    runlog_append.add_argument("--open-before", type=int, required=True)
    runlog_append.add_argument("--total-after", type=int, required=True)
    runlog_append.add_argument("--open-after", type=int, required=True)
    runlog_append.add_argument("--command-line", required=True)
    runlog_append.add_argument("--resume-flags-used", required=True)
    runlog_append.add_argument("--error", default="")
    runlog_append.set_defaults(func=command_runlog_append)

    runlog_summary = subparsers.add_parser("runlog-summary")
    runlog_summary.add_argument("--run-id", required=True)
    runlog_summary.add_argument("--agent", required=True)
    runlog_summary.add_argument("--reason", required=True)
    runlog_summary.set_defaults(func=command_runlog_summary)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
