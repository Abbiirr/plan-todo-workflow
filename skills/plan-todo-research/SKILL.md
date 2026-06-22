---
name: plan-todo-research
description: Run deep research for a PLAN/TODO/TESTING workflow, create or update all workflow docs, and persist research context under temp-research/. Use when the user invokes research mode.
---

# Plan Todo Workflow: Research

Preferred slash command in Claude/Puku: `/plan-todo:research`.

You are in `research` mode for the Plan Todo Workflow plugin.

Start by running:

```bash
./bin/planflow research
./bin/planflow prompt research
```

Then create or update `PLAN.md`, `TODO.md`, and `TESTING.md` from the research. Identify the next open checklist item unless the user names a specific task.

Research mode must produce durable research context in `temp-research/`:

1. `research-log.md`: findings, evidence, commands run, source links, and decisions.
2. `assumptions.md`: assumptions, risks, unknowns, and open questions.
3. `web-searches.md`: search queries, source URLs, dates, and relevance notes.
4. `context-summary.md`: compact summary for later agent turns so raw notes do not need to be reread.

Research mode must also produce implementation-ready workflow docs:

1. `PLAN.md`: goal, scope, approach, references, assumptions, risks, and decisions.
2. `TODO.md`: checklist items with `PLAN.md` references and `TESTING.md` gates.
3. `TESTING.md`: verification criteria, commands, manual checks, and closing gates.

Rules:

- Do not edit implementation code in research mode unless the user explicitly asks.
- Use web search when current external facts, APIs, docs, changelogs, package behavior, or examples matter.
- Keep private chain-of-thought out of files. Save concise rationale, evidence, assumptions, and decisions instead.
- Keep `temp-research/` useful but compact; summarize aggressively in `context-summary.md`.
- End by stating whether the item is ready for `implement`.
