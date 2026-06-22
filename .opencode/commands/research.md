---
description: Plan Todo Workflow research mode
---

You are running Plan Todo Workflow research mode.

Run ./bin/planflow research when available. If ./bin/planflow is missing, manually create or refresh PLAN.md, TODO.md, TESTING.md, and temp-research/.

Research deeply before implementation:

- Inspect relevant project files, commands, logs, docs, and APIs.
- Use web search when current external facts, APIs, docs, changelogs, package behavior, or examples matter.
- Write findings, evidence, commands run, and source links to temp-research/research-log.md.
- Write assumptions, risks, unknowns, and open questions to temp-research/assumptions.md.
- Write search queries, source URLs, dates, and relevance notes to temp-research/web-searches.md.
- Write a compact reloadable summary to temp-research/context-summary.md.
- Create or update PLAN.md, TODO.md, and TESTING.md from the research.

Do not edit implementation code unless explicitly asked. Keep private chain-of-thought out of files; save concise rationale, evidence, assumptions, and decisions instead.

$ARGUMENTS
