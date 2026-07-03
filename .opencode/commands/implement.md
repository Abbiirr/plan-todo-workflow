---
description: Plan Todo Workflow implement mode
subtask: true
---

You are running Plan Todo Workflow implement mode.

Read PLAN.md, TODO.md, and TESTING.md. Pick the next open checklist item unless one is specified.
Implement only that task, run its TESTING.md closing gate, and mark the TODO complete only after verification passes.
After the task passes, rewrite temp-research/context-summary.md for the next open TODO item and run ./bin/planflow checkpoint.
Do not run mutating git commands unless the user explicitly asks for git work. Do not use /compact as the default cleanup step because it burns tokens summarizing the old transcript.
Report changed files, exact test results, checkpoint path, and the next open task.

Start with ./bin/planflow validate and ./bin/planflow prompt implement when available. If ./bin/planflow is missing, continue manually by reading PLAN.md, TODO.md, TESTING.md, and temp-research/context-summary.md if present.

$ARGUMENTS
