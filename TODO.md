# Todo

## Context-Saving Execution

- [x] Research whether the current workflow actually saves context and identify the failure mode. Reference: PLAN.md#findings. Gate: TESTING.md#research-gate.
- [x] Fix `planflow-loop` helper resolution so external target repos do not need their own `bin/planflow` or `scripts/planflow.py`. Reference: PLAN.md#approach. Gate: TESTING.md#loop-portability.
- [x] Ship loop scripts in the installable plugin copy instead of documenting a feature that is stripped from distribution. Reference: PLAN.md#approach. Gate: TESTING.md#package-validation.
- [x] Add OpenCode command subtask isolation for TUI usage. Reference: PLAN.md#inner-subagents. Gate: TESTING.md#opencode-subtask.
- [x] Update docs and generated handoff text to distinguish fresh-worker context saving from resume/continue context carryover. Reference: PLAN.md#real-context-saving. Gate: TESTING.md#docs-gate.
- [x] Run an end-to-end OpenCode fresh-worker smoke against a separate target repo with more than one TODO item and record process/session evidence. Reference: PLAN.md#real-context-saving. Gate: TESTING.md#opencode-fresh-worker-smoke. Evidence: temp target `planflow-external-opencode-smoke-20260703-112032`, two fake OpenCode worker PIDs, identical 570-character prompt hash, no `--continue`/`--session`, no target-local helper.
- [x] Add a documented optional Codex subagent pattern for read-only fan-out inside one fresh worker. Reference: PLAN.md#inner-subagents. Gate: TESTING.md#subagent-guidance.
- [x] Add context and token tracking so `planflow-loop` prints closeout numbers and writes `.planflow/RUNLOG.jsonl` after every workflow run. Reference: PLAN.md#context-and-token-tracking. Gate: TESTING.md#context-and-token-tracker.
