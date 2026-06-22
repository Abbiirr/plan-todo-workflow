# Plan Todo Workflow

Turn `PLAN.md`, `TODO.md`, and `TESTING.md` into an agent workflow that can run for hours without losing the plot.

You bring the researched plan. The plugin gives your agent three disciplined modes:

- `setup` prepares or audits the workflow files.
- `research` turns the next checklist item into implementation-ready context.
- `implement` does one task, runs its gate, and only marks it done when verification passes.

The point is simple: plan once, work in small gated tasks, and make the agent prove each task is done.

## Install

### Codex

```bash
codex plugin marketplace add Abbiirr/plan-todo-workflow
codex plugin add plan-todo-workflow@plan-todo-workflow
```

Then start a new Codex session and ask for a mode:

```text
Use plan-todo-workflow setup mode.
Use plan-todo-workflow research mode.
Use plan-todo-workflow implement mode.
```

Codex app users can add the same marketplace from the plugin UI after the repo is published.

### Claude Code

```bash
claude plugin marketplace add Abbiirr/plan-todo-workflow
claude plugin install plan-todo-workflow@plan-todo-workflow
```

Then run:

```text
/plan-todo-workflow:setup
/plan-todo-workflow:research
/plan-todo-workflow:implement
```

### OpenCode

OpenCode does not use the Codex or Claude marketplace manifests. Use a checkout of this repo and add the plugin to your project `opencode.json`:

```json
{
  "plugin": ["/absolute/path/to/plan-todo-workflow/opencode/plan-todo-workflow.ts"]
}
```

For commands, copy or symlink the bundled command files:

```bash
mkdir -p ~/.config/opencode/commands
ln -sf /absolute/path/to/plan-todo-workflow/.opencode/commands/*.md ~/.config/opencode/commands/
```

Then run:

```bash
opencode run --command setup
opencode run --command research
opencode run --command implement
```

### Puku

Puku direct plugin loading works:

```bash
puku-cli --plugin-dir /absolute/path/to/plan-todo-workflow/plugins/plan-todo-workflow
```

Then run:

```text
/plan-todo-workflow:setup
/plan-todo-workflow:research
/plan-todo-workflow:implement
```

Marketplace metadata is included, but local `puku-cli plugin marketplace add` currently fails on this machine before reading the manifest. Direct loading and validation pass.

## Commands

| Mode | What it does |
| --- | --- |
| `setup` | Creates or audits `PLAN.md`, `TODO.md`, and `TESTING.md`. No feature implementation. |
| `research` | Reads the plan and next open TODO, gathers code/doc/test context, and prepares implementation notes. |
| `implement` | Implements the next open gated task, runs the verification gate, and marks the TODO complete only after passing evidence. |

## Workflow Files

`PLAN.md` is the source of truth for the researched plan:

- goal and scope
- references and source material
- approach and architecture
- risks, assumptions, and decisions

`TODO.md` is the execution queue:

```markdown
- [ ] Add the small feature. Reference: PLAN.md#approach. Gate: TESTING.md#task-1.
```

`TESTING.md` is the closeout contract:

- acceptance criteria
- commands to run
- manual verification steps
- closing gate for each TODO item

## Shared Script

The plugin ships a small local helper:

```bash
./bin/planflow setup
./bin/planflow status
./bin/planflow validate
./bin/planflow prompt setup
./bin/planflow prompt research
./bin/planflow prompt implement
```

Use `PLANFLOW_ROOT=/path/to/project` when running the helper outside the target repo.

## Repository Layout

```text
.agents/plugins/marketplace.json       Codex marketplace
.claude-plugin/marketplace.json        Claude Code marketplace
.puku-plugin/marketplace.json          Puku marketplace metadata
plugins/plan-todo-workflow/            Installable plugin package
skills/setup/SKILL.md                  setup mode
skills/research/SKILL.md               research mode
skills/implement/SKILL.md              implement mode
opencode/plan-todo-workflow.ts         OpenCode plugin
.opencode/commands/                    OpenCode command files
scripts/planflow.py                    Shared workflow engine
```

## Development

Sync the installable plugin copy after editing root plugin files:

```bash
./scripts/sync-plugin-copy.sh
```

Run validation:

```bash
python3 scripts/validate-package.py
./bin/planflow validate
```

See [docs/INSTALL.md](docs/INSTALL.md) for host-specific install notes and [docs/RELEASE.md](docs/RELEASE.md) for the release checklist.
