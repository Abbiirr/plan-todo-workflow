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
Make missing workflow structure explicit, preserve existing content, and finish with readiness for research mode.""",
        "research": """You are running Plan Todo Workflow research mode.

Read PLAN.md, TODO.md, and TESTING.md. Pick the next open checklist item unless one is specified.
Gather the exact code, docs, commands, assumptions, and risks needed for implementation. Do not edit implementation code unless explicitly asked.""",
        "implement": """You are running Plan Todo Workflow implement mode.

Read PLAN.md, TODO.md, and TESTING.md. Pick the next open checklist item unless one is specified.
Implement only that task, run its TESTING.md closing gate, and mark the TODO complete only after verification passes.
Report changed files, exact test results, and the next open task.""",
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
        ("status", command_status),
        ("validate", command_validate),
    ):
        subparser = subparsers.add_parser(name)
        subparser.set_defaults(func=func)

    prompt_parser = subparsers.add_parser("prompt")
    prompt_parser.add_argument("mode", choices=("setup", "research", "implement"))
    prompt_parser.set_defaults(func=command_prompt)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
