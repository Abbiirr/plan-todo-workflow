# Plan Todo Workflow

A small cross-agent plugin for the workflow where:

- `PLAN.md` contains the researched plan and design decisions.
- `TODO.md` contains checklist tasks that reference `PLAN.md`.
- `TESTING.md` contains verification criteria and closing gates for each task.

The first version ships three modes:

- `setup`: create or inspect the workflow files and normalize the expected structure.
- `research`: read the plan and open TODO items, then produce research notes before edits.
- `implement`: pick the next open TODO item, implement it, run its gates, and only mark it done when verification passes.

## Layout

```text
.codex-plugin/plugin.json     Codex plugin manifest
.claude-plugin/plugin.json    Claude Code and Puku plugin manifest
skills/setup/SKILL.md         :setup mode
skills/research/SKILL.md      :research mode
skills/implement/SKILL.md     :implement mode
opencode/plan-todo-workflow.ts
scripts/planflow.py           Shared workflow engine
bin/planflow                  Executable wrapper
```

## Install

See [docs/INSTALL.md](docs/INSTALL.md) for Codex, Claude Code, Puku, and OpenCode install paths.

Marketplace status:

- Codex marketplace: `.agents/plugins/marketplace.json`
- Claude Code marketplace: `.claude-plugin/marketplace.json`
- Puku marketplace: `.puku-plugin/marketplace.json`
- OpenCode local plugin/config: `.opencode/` and `opencode/`
- Installable marketplace plugin copy: `plugins/plan-todo-workflow/`

## Use

Codex:

```bash
codex exec -C /path/to/repo "$(./bin/planflow prompt implement)"
```

Claude Code or Puku:

```bash
puku-cli --plugin-dir /path/to/plan-todo-workflow
```

Then invoke `/plan-todo-workflow:setup`, `/plan-todo-workflow:research`, or `/plan-todo-workflow:implement`.

OpenCode:

Add the plugin module path to `opencode.json`:

```json
{
  "plugin": ["./opencode/plan-todo-workflow.ts"]
}
```

When the config file is inside `.opencode/`, use `../opencode/plan-todo-workflow.ts`.
The OpenCode plugin registers command modes named `setup`, `research`, and `implement`, and injects system guidance for `:setup`, `:research`, and `:implement`.

## Shared Script

```bash
./bin/planflow setup
./bin/planflow status
./bin/planflow validate
./bin/planflow prompt setup
./bin/planflow prompt research
./bin/planflow prompt implement
```

Set `PLANFLOW_ROOT=/path/to/project` when running from outside the target repository.

## Release

See [docs/RELEASE.md](docs/RELEASE.md).
