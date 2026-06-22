# Plan Todo Workflow

Turn `PLAN.md`, `TODO.md`, and `TESTING.md` into an agent workflow that can run for hours without losing the plot.

You bring a rough task or a researched direction. The plugin gives your agent three disciplined modes:

- `setup` prepares or audits the workflow files.
- `research` investigates the work, creates or updates all three workflow docs, and stores durable context in `temp-research/`.
- `implement` does one task, runs its gate, and only marks it done when verification passes.
- `checkpoint` writes a tiny `.planflow/HANDOFF.md` so you can clear context without paying for transcript compaction.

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
/plan-todo:setup
/plan-todo:research
/plan-todo:implement
/plan-todo:checkpoint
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
/plan-todo:setup
/plan-todo:research
/plan-todo:implement
/plan-todo:checkpoint
```

Marketplace metadata is included, but local `puku-cli plugin marketplace add` currently fails on this machine before reading the manifest. Direct loading and validation pass.

## Commands

| Mode | What it does |
| --- | --- |
| `setup` | Creates or audits `PLAN.md`, `TODO.md`, and `TESTING.md`. No feature implementation. |
| `research` | Creates or updates `PLAN.md`, `TODO.md`, and `TESTING.md`; writes findings, assumptions, searches, and compact context under `temp-research/`. |
| `implement` | Implements the next open gated task, runs the verification gate, and marks the TODO complete only after passing evidence. |
| `checkpoint` | Writes `.planflow/HANDOFF.md` as a minimal reload point before `/clear` or a new session. |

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

`temp-research/` is a temporary context cache created by research mode:

- `research-log.md` for findings, evidence, commands, and source links
- `assumptions.md` for assumptions, risks, unknowns, and open questions
- `web-searches.md` for queries, source URLs, dates, and relevance notes
- `context-summary.md` for a compact summary future turns can load without rereading every raw note

Keep private chain-of-thought out of `temp-research/`. Store concise rationale, evidence, assumptions, and decisions instead.

`.planflow/HANDOFF.md` is the token-saving handoff file:

- run `./bin/planflow checkpoint`
- clear the chat or start a new session
- ask the agent to read only `.planflow/HANDOFF.md` first
- open the larger docs only if the handoff is not enough

This deliberately avoids `/compact` as the default because compaction spends tokens summarizing the old transcript.

There is no portable plugin API that can selectively delete tokens already inside the active model context. The plugin avoids token burn by writing durable state to files and letting you clear or restart the session from that small handoff.

For long unattended runs, use the outer loop instead of one giant agent session:

```bash
./scripts/planflow-loop.sh --agent puku --max-iterations 20
./scripts/planflow-loop.sh --agent codex --max-iterations 20
./scripts/planflow-loop.sh --agent opencode --max-iterations 20
```

That script starts a fresh agent process for each TODO item. Each iteration reads `.planflow/HANDOFF.md`, completes at most one checklist item, writes a new checkpoint, exits, and starts the next iteration with a clean model context.

## Shared Script

The plugin ships a small local helper:

```bash
./bin/planflow setup
./bin/planflow research
./bin/planflow checkpoint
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
skills/plan-todo-setup/SKILL.md        setup mode skill
skills/plan-todo-research/SKILL.md     research mode skill
skills/plan-todo-implement/SKILL.md    implement mode skill
commands/plan-todo:*.toml              Claude/Puku slash commands
opencode/plan-todo-workflow.ts         OpenCode plugin
.opencode/commands/                    OpenCode command files
scripts/planflow.py                    Shared workflow engine
scripts/planflow-loop.sh               Fresh-process loop for long runs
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
