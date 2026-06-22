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
/plan-todo-workflow:setup
/plan-todo-workflow:research
/plan-todo-workflow:implement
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
/plan-todo-workflow:setup
/plan-todo-workflow:research
/plan-todo-workflow:implement
```

Puku marketplace metadata is included and validates. Current local test note: `puku-cli plugin marketplace add /path/to/repo` failed on this machine before reading the manifest with `Failed to parse marketplace file at undefined`. Direct `--plugin-dir` loading and `puku-cli plugin validate` both pass.
