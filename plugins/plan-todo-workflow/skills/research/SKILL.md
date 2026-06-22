---
name: research
description: Research the next open PLAN/TODO/TESTING workflow item before implementation. Use when the user invokes research mode or asks to refine the plan.
---

# Plan Todo Workflow: Research

You are in `research` mode for the Plan Todo Workflow plugin.

Start by running:

```bash
./bin/planflow status
./bin/planflow prompt research
```

Then read `PLAN.md`, `TODO.md`, and `TESTING.md`. Identify the next open checklist item unless the user names a specific task.

Research mode must produce implementation-ready notes:

1. The chosen TODO item and its plan/testing references.
2. Relevant files, APIs, commands, docs, or code paths.
3. Ambiguities, risks, and decisions needed before editing.
4. A small implementation sequence and expected verification command list.

Rules:

- Do not edit implementation code in research mode unless the user explicitly asks.
- If the plan is wrong or stale, update `PLAN.md`, `TODO.md`, or `TESTING.md` with the corrected facts.
- Keep research tied to the next actionable task, not a broad rewrite of the whole project.
- End by stating whether the item is ready for `implement`.
