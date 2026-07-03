# Plan

## Goal

Make Plan Todo Workflow's context-saving claim true and testable.

The workflow must support two execution styles:

1. A real token-saving loop: an outer deterministic loop starts a fresh worker process for each TODO item, and each worker reads only `.planflow/HANDOFF.md` plus narrowly needed files.
2. Optional inner subagents: a fresh worker may spawn bounded subagents for read-only exploration, validation, or review, then write only compact findings back into the durable workflow files.

## Context And References

- `scripts/planflow.py` is the shared workflow engine. It already accepts `--root` and can write `.planflow/HANDOFF.md` for an external target repo.
- `scripts/planflow-loop.ps1` and `scripts/planflow-loop.sh` are the unattended outer-loop entrypoints.
- OpenCode `run` starts a fresh session unless `--continue` or `--session` is used. Official docs: https://opencode.ai/docs/cli/
- OpenCode commands support `subtask: true`, which forces subagent invocation and avoids polluting the primary context. Official docs: https://opencode.ai/docs/commands/
- Codex subagents are explicitly spawned child agents whose results are consolidated by the parent. Official docs: https://developers.openai.com/codex/subagents
- Codex resume/continue flows are continuity features, not context-saving features. Official CLI reference: https://developers.openai.com/codex/cli/reference

## Execution Model

### Real Context Saving

The only reliable context-saving path is:

1. Keep long-lived state in files: `PLAN.md`, `TODO.md`, `TESTING.md`, `temp-research/context-summary.md`, and `.planflow/HANDOFF.md`.
2. Start a new worker process for each TODO item.
3. Give the worker a short prompt: read `.planflow/HANDOFF.md`, complete one TODO item, run its gate, update compact context, checkpoint, exit.
4. Do not use resume/continue/session carryover in the loop.

This reduces the next worker's initial context because the prior transcript is not loaded. It does not reduce total work tokens to zero; it shifts memory from chat transcript to compact files.

### Inner Subagents

Inner subagents can help, but they are not the primary context-saving mechanism.

Use them for:

- read-only codebase exploration;
- independent docs/API research;
- parallel test/log triage;
- review of a completed slice.

Avoid them for:

- broad implementation over overlapping files;
- marking TODOs complete;
- owning the final verification gate.

The outer worker remains responsible for:

- choosing one TODO item;
- integrating subagent findings;
- editing workflow docs;
- running or confirming `TESTING.md` gates;
- writing the next `.planflow/HANDOFF.md`.

### Context And Token Tracking

The loop must give the user numbers after it ends. Each run writes `.planflow/RUNLOG.jsonl` with one worker event per launched process and one summary event at closeout.

Tracked values:

- worker count and completed worker count;
- TODO progress from first observed open count to final open count;
- whether resume/session flags were used;
- exact prompt chars, bytes, and SHA-256;
- exact `.planflow/HANDOFF.md` and `temp-research/context-summary.md` chars and bytes;
- approximate token estimates for the prompt, handoff, and context summary;
- actual token fields when a CLI/wrapper provides usage through `PLANFLOW_INPUT_TOKENS`, `PLANFLOW_OUTPUT_TOKENS`, `PLANFLOW_TOTAL_TOKENS`, and `PLANFLOW_TOKEN_SOURCE`.

Actual token usage remains reported as unavailable when the underlying agent CLI does not expose it. The plugin should not invent precise model usage.

## Findings

1. The old loop did not work for target repos that only had workflow state. It resolved `planflow` from the target repo, so a target like `K:\projects\ai\stt` with `.planflow/HANDOFF.md` but no `bin/planflow` or `scripts/planflow.py` failed before OpenCode was launched.
2. The plugin package documented `planflow-loop` as user-facing, but the sync/validation logic removed loop scripts from the installable plugin copy.
3. OpenCode command registrations only contained `description` and `template`; they did not set `subtask: true`, so TUI usage still ran in the primary context.
4. Global plus project-local OpenCode plugin loading can duplicate command/system-prompt injection. The target should prefer one install path.
5. Context saving is measurable by checking process/session boundaries and prompt size: repeated worker launches should receive the same short prompt and should not use `--continue`, `--session`, `codex exec resume`, or equivalent resume flags.

## Approach

1. Fix loop helper resolution so the loop uses the plugin checkout/package helper with `--root <target>`.
2. Ship `planflow-loop.sh` and `planflow-loop.ps1` in the installable plugin copy.
3. Mark OpenCode workflow commands as `subtask: true` for TUI context isolation.
4. Update generated handoff and README examples to run the loop from the plugin checkout/package with an explicit target root.
5. Add regression tests for an external target root that has workflow files but no target-local `bin/planflow` or `scripts/planflow.py`.
6. Document the outer/inner-agent rule: fresh outer worker owns one TODO; optional inner subagents return compact evidence; only compact findings persist.
7. Add a run log and closeout summary so every loop reports context and token-tracking numbers after it ends.

## Risks And Decisions

- Resume and continue flows intentionally restore prior session context. They must not be used in the token-saving loop.
- Subagents can increase total token usage. They save primary-context pollution, not total model work.
- Fresh workers can fail if `.planflow/HANDOFF.md` or `temp-research/context-summary.md` is stale or too vague.
- Parallel write-heavy subagents can conflict. Default subagents to read-only unless write scopes are disjoint.
- The plugin must stay portable across OpenCode, Codex, Claude/Puku, and plain shell loops. Codex-specific subagents should remain optional guidance rather than a required runtime dependency.
- Exact model token usage depends on agent CLI support. Without usage output, the workflow reports exact prompt/file sizes plus approximate token estimates and labels actual tokens unavailable.
