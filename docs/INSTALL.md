# Install Plan Todo Workflow

This repo is one source tree for Codex, Claude Code, Puku, and OpenCode. Codex and Claude use marketplace manifests. OpenCode uses a TypeScript plugin path and command files.

## Codex

```bash
codex plugin marketplace add Abbiirr/plan-todo-workflow
codex plugin add plan-todo-workflow@plan-todo-workflow
```

Local test:

```bash
codex plugin marketplace add .
codex plugin add plan-todo-workflow@plan-todo-workflow
```

Modes:

```text
Use plan-todo-workflow setup mode.
Use plan-todo-workflow research mode.
Use plan-todo-workflow implement mode.
```

## Claude Code

```bash
claude plugin marketplace add Abbiirr/plan-todo-workflow
claude plugin install plan-todo-workflow@plan-todo-workflow
```

Local test:

```bash
claude plugin marketplace add .
claude plugin install plan-todo-workflow@plan-todo-workflow
```

Modes:

```text
/plan-todo:setup
/plan-todo:research
/plan-todo:implement
/plan-todo:checkpoint
```

## OpenCode

Use a checkout of this repo and point OpenCode at the plugin module:

```json
{
  "plugin": ["/absolute/path/to/plan-todo-workflow/opencode/plan-todo-workflow.ts"]
}
```

Install command files globally:

```bash
mkdir -p ~/.config/opencode/commands
ln -sf /absolute/path/to/plan-todo-workflow/.opencode/commands/*.md ~/.config/opencode/commands/
```

Or copy `.opencode/commands/*.md` into a project’s `.opencode/commands/`.

Modes:

```bash
opencode run --command setup
opencode run --command research
opencode run --command implement
```

## Puku

Direct plugin loading:

```bash
puku-cli --plugin-dir /absolute/path/to/plan-todo-workflow/plugins/plan-todo-workflow
```

Modes:

```text
/plan-todo:setup
/plan-todo:research
/plan-todo:implement
/plan-todo:checkpoint
```

Puku marketplace metadata is included and validates. Current local test note: `puku-cli plugin marketplace add /path/to/repo` failed on this machine before reading the manifest with `Failed to parse marketplace file at undefined`. Direct `--plugin-dir` loading and `puku-cli plugin validate` both pass.

## Long Runs Without Context Burn

Do not run one giant session for hours. Use the loop script so each TODO item gets a fresh model context:

```bash
./scripts/planflow-loop.sh --agent puku --max-iterations 20
./scripts/planflow-loop.sh --agent codex --max-iterations 20
./scripts/planflow-loop.sh --agent opencode --max-iterations 20
```

Each iteration reads `.planflow/HANDOFF.md`, works one checklist item, checkpoints, exits, and starts the next iteration fresh.
