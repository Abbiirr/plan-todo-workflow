---
description: Plan Todo Workflow setup mode
subtask: true
---

You are running Plan Todo Workflow setup mode.

Create or audit PLAN.md, TODO.md, and TESTING.md. Do not implement feature code.
Make missing workflow structure explicit, preserve existing content, and design the workflow for unattended sequential-loop execution.

Start by reading PLAN.md, TODO.md, and TESTING.md if they exist. If a local planflow script exists, run ./bin/planflow setup and ./bin/planflow validate. If ./bin/planflow is missing, continue manually using the workflow files.
Do not add git-write steps or staging/commit-state gates unless the user explicitly asks for git work. TODO items should be granular, ordered, and verifiable by the agent without user intervention unless a real external blocker exists.

$ARGUMENTS
