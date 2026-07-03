# Testing

## Research Gate

Criteria:

- The research distinguishes fresh-worker context saving from session resume/continue.
- Findings cite local code paths and official OpenCode/Codex documentation.
- The outer-worker plus optional inner-subagent model is documented in `PLAN.md`.

Closing gate:

```powershell
Select-String -Path PLAN.md -Pattern "Real Context Saving","Inner Subagents","resume"
Select-String -Path temp-research\research-log.md -Pattern "OpenCode","Codex","subtask"
```

## Loop Portability

Criteria:

- `scripts/planflow-loop.ps1` and `scripts/planflow-loop.sh` resolve the planflow helper from the plugin checkout/package, not from the target repo.
- The loop still passes `--root <target>` to the helper.
- A target repo with `PLAN.md`, `TODO.md`, `TESTING.md`, and no target-local helper can checkpoint and exit when no TODOs are open.

Closing gate:

```powershell
python -m unittest tests.test_planflow
```

## Package Validation

Criteria:

- The installable plugin copy contains the loop scripts.
- Root and distribution copies stay synchronized.
- Existing manifest and OpenCode config validation still passes.

Closing gate:

```powershell
python scripts\validate-package.py
.\bin\planflow.cmd validate
```

## OpenCode Subtask

Criteria:

- `opencode/plan-todo-workflow.ts` registers workflow commands with `subtask: true`.
- `.opencode/commands/*.md` contains `subtask: true` for local command-file testing.
- `opencode debug config` shows the workflow commands still resolve.

Closing gate:

```powershell
Select-String -Path opencode\plan-todo-workflow.ts -Pattern "subtask: true"
opencode debug config
```

## Docs Gate

Criteria:

- `README.md` explains that resume/continue is not context saving.
- `README.md` shows running `planflow-loop` from the plugin checkout/package with `--root` or `-Root`.
- `scripts/planflow.py` generated handoff text uses the same portable loop shape.

Closing gate:

```powershell
Select-String -Path README.md -Pattern "resume","planflow-loop","--root","subtask"
Select-String -Path scripts\planflow.py -Pattern "planflow-loop","--root"
```

## OpenCode Fresh Worker Smoke

Criteria:

- A separate target repo has at least two TODO items.
- `planflow-loop.ps1 -Agent opencode -Root <target>` launches a fresh `opencode run --command implement` worker per TODO item.
- The command line does not include `--continue` or `--session`.
- Evidence records process/session IDs, prompt length, TODO count before each iteration, and final TODO state.

Closing gate:

```powershell
# Use a temporary target root and a fake opencode shim for deterministic CI.
# Use a real opencode target smoke manually when credentials and model budget are acceptable.
```

## Context And Token Tracker

Criteria:

- `planflow-loop` prints a run summary after complete, failed, or max-iteration exits.
- `.planflow/RUNLOG.jsonl` contains worker events for launched agents and a summary event after closeout.
- The summary includes worker counts, TODO progress, resume/session flag usage, prompt metrics, handoff/context metrics, tracked reload token estimate, and honest actual-token availability.
- The deterministic OpenCode shim smoke proves a multi-TODO run records one fresh worker event per TODO item without `--continue` or `--session`.

Closing gate:

```powershell
python -m unittest tests.test_planflow
python scripts\validate-package.py
.\bin\planflow.cmd validate
```

## Subagent Guidance

Criteria:

- Documentation states that inner subagents are optional and should default to read-only bounded work.
- The parent worker remains responsible for final verification and TODO completion.
- Handoff files carry compact subagent findings, not raw transcripts.

Closing gate:

```powershell
Select-String -Path PLAN.md -Pattern "outer worker","Inner Subagents","compact findings"
```
