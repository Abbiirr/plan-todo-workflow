#!/usr/bin/env python3
"""Shared PLAN.md/TODO.md/TESTING.md workflow helper."""

from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path


WORKFLOW_FILES = ("PLAN.md", "TODO.md", "TESTING.md")
RESEARCH_DIR = "temp-research"
PLANFLOW_DIR = ".planflow"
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
./scripts/planflow-loop.sh --agent codex --max-iterations 20
./scripts/planflow-loop.sh --agent puku --max-iterations 20
./scripts/planflow-loop.sh --agent opencode --max-iterations 20
```

Each worker should read `.planflow/HANDOFF.md` first, complete at most one TODO item, verify it, write a new checkpoint, and exit.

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
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
