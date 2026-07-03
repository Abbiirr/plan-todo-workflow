# Plan Todo Workflow

Turn `PLAN.md`, `TODO.md`, and `TESTING.md` into an agent workflow that can run for hours without losing the plot.

You bring a rough task or a researched direction. The plugin gives your agent three disciplined modes:

- `setup` prepares or audits the workflow files.
- `research` investigates the work, creates or updates all three workflow docs, and stores durable context in `temp-research/`.
- `implement` does one task, runs its gate, and only marks it done when verification passes.
- `checkpoint` writes a tiny `.planflow/HANDOFF.md` so the sequential loop can hand off state without carrying the old transcript.

The point is simple: plan once, work in small gated tasks, and make the agent prove each task is done.

The workflow is designed for unattended sequential execution. It does not include git writes in generated plans or gates unless the user explicitly asks for git work.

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
/plan-todo-setup
/plan-todo-research
/plan-todo-implement
/plan-todo-checkpoint
```

### OpenCode

OpenCode does not use the Codex or Claude marketplace manifests. Use a checkout of this repo and add the plugin to your project `.opencode/opencode.json`:

```bash
/absolute/path/to/plan-todo-workflow/scripts/install-opencode-project.sh
```

Windows PowerShell:

```powershell
K:\path\to\plan-todo-workflow\scripts\install-opencode-project.ps1
```

Or add the config manually:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "plugin": ["/absolute/path/to/plan-todo-workflow/opencode/plan-todo-workflow.ts"]
}
```

Start the TUI from that project:

```bash
opencode
```

Then type the commands directly into the TUI input:

```text
/setup
/research
/implement
/checkpoint
```

Headless runs work too:

```bash
opencode run --command setup
opencode run --command research
opencode run --command implement
opencode run --command checkpoint
```

Project-local `.opencode/opencode.json` is the recommended path. In local testing, relying only on global OpenCode config could fail command resolution in some directories.

### Puku

Puku uses the same slash commands as Claude Code. Inside an interactive Puku session, add the marketplace from the explicit Puku marketplace file:

```text
/plugin marketplace add /absolute/path/to/plan-todo-workflow/.puku-plugin/marketplace.json
/plugin install plan-todo-workflow@plan-todo-workflow
/reload-plugins
```

For one-off local testing, direct plugin loading also works:

```bash
puku-cli --plugin-dir /absolute/path/to/plan-todo-workflow/plugins/plan-todo-workflow
```

Then run:

```text
/plan-todo-setup
/plan-todo-research
/plan-todo-implement
/plan-todo-checkpoint
```

Note: `puku-cli plugin marketplace add /path/to/repo` currently fails on this machine before reading the manifest. The interactive `/plugin marketplace add /path/to/.puku-plugin/marketplace.json` path works.

## Commands

| Mode | What it does |
| --- | --- |
| `setup` | Creates or audits `PLAN.md`, `TODO.md`, and `TESTING.md`. No feature implementation. |
| `research` | Creates or updates `PLAN.md`, `TODO.md`, and `TESTING.md`; writes findings, assumptions, searches, and compact context under `temp-research/`. |
| `implement` | Implements the next open gated task, runs the verification gate, and marks the TODO complete only after passing evidence. |
| `checkpoint` | Writes `.planflow/HANDOFF.md` as a minimal reload point for the next sequential loop iteration. |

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

Do not use git writes as workflow gates unless explicitly requested. Avoid `git add`, `git commit`, `git push`, branch operations, and staging/commit-state checks in generated `TODO.md` or `TESTING.md`; verification should come from tests, runtime checks, imports, and read-only inspection.

`temp-research/` is a temporary context cache created by research mode:

- `research-log.md` for findings, evidence, commands, and source links
- `assumptions.md` for assumptions, risks, unknowns, and open questions
- `web-searches.md` for queries, source URLs, dates, and relevance notes
- `context-summary.md` for a compact summary future turns can load without rereading every raw note

Keep private chain-of-thought out of `temp-research/`. Store concise rationale, evidence, assumptions, and decisions instead.

`.planflow/HANDOFF.md` is the token-saving handoff file:

- run `./bin/planflow checkpoint`
- let `planflow-loop` start the next fresh worker process from the plugin checkout or package
- have that worker read only `.planflow/HANDOFF.md` first
- open the larger docs only if the handoff is not enough

`.planflow/RUNLOG.jsonl` is the workflow accounting trail. It is written by `planflow-loop` and contains one JSON worker event per launched agent plus a final summary event for the user-facing closeout numbers.

This deliberately avoids `/compact` as the default because compaction spends tokens summarizing the old transcript.

There is no portable plugin API that can selectively delete tokens already inside the active model context. The plugin avoids token burn by writing durable state to files, then running the next TODO item in a fresh worker process.

Continuing or resuming an existing agent session is not the token-saving path. `opencode run --continue`, `opencode run --session`, `codex exec resume`, and equivalent resume flows deliberately carry prior conversation state. Use them only when continuity is more important than a small context window.

For long unattended runs, use the sequential loop instead of one giant agent session:

```bash
/path/to/plan-todo-workflow/scripts/planflow-loop.sh --root /path/to/project --agent puku --max-iterations 20
/path/to/plan-todo-workflow/scripts/planflow-loop.sh --root /path/to/project --agent codex --max-iterations 20
/path/to/plan-todo-workflow/scripts/planflow-loop.sh --root /path/to/project --agent opencode --max-iterations 20
```

Windows PowerShell:

```powershell
K:\path\to\plan-todo-workflow\scripts\planflow-loop.ps1 -Root K:\path\to\project -Agent puku -MaxIterations 20
K:\path\to\plan-todo-workflow\scripts\planflow-loop.ps1 -Root K:\path\to\project -Agent codex -MaxIterations 20
K:\path\to\plan-todo-workflow\scripts\planflow-loop.ps1 -Root K:\path\to\project -Agent opencode -MaxIterations 20
```

That script starts a fresh agent process for each TODO item. Each iteration reads `.planflow/HANDOFF.md`, completes at most one checklist item, writes a new checkpoint, exits, and lets the loop start the next iteration with a clean model context.

When the loop ends, it prints a run summary and writes `.planflow/RUNLOG.jsonl`. The summary reports worker count, TODO progress, resume/session flag usage, exact prompt size and hash, exact handoff/context-summary sizes, an approximate tracked reload-token estimate, and actual token usage when an agent wrapper exposes it. If the underlying CLI does not report usage, actual tokens are labeled unavailable instead of guessed.

For OpenCode TUI usage, the plugin marks workflow commands as subtasks. This keeps `/setup`, `/research`, `/implement`, and `/checkpoint` work out of the primary chat context when OpenCode supports command subtasks. This is useful for interactive use, but it is not a replacement for the fresh-process loop above.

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

Windows:

```powershell
.\bin\planflow.cmd setup
.\bin\planflow.cmd research
.\bin\planflow.cmd checkpoint
.\bin\planflow.cmd status
.\bin\planflow.cmd validate
.\bin\planflow.cmd prompt setup
.\bin\planflow.cmd prompt research
.\bin\planflow.cmd prompt implement
```

Use `PLANFLOW_ROOT=/path/to/project` when running the helper outside the target repo.

## Repository Layout

```text
.agents/plugins/marketplace.json       Codex marketplace
.claude-plugin/marketplace.json        Claude Code marketplace
.puku-plugin/marketplace.json          Puku marketplace metadata
plugins/plan-todo-workflow/            Installable plugin package
skills/plan-todo-setup/SKILL.md        setup mode skill, exposed as /plan-todo-setup
skills/plan-todo-research/SKILL.md     research mode skill, exposed as /plan-todo-research
skills/plan-todo-implement/SKILL.md    implement mode skill, exposed as /plan-todo-implement
skills/plan-todo-checkpoint/SKILL.md   checkpoint mode skill, exposed as /plan-todo-checkpoint
commands/plan-todo:*.toml              compatibility command files
opencode/plan-todo-workflow.ts         OpenCode plugin
.opencode/commands/                    OpenCode command files
scripts/planflow.py                    Shared workflow engine
scripts/install-opencode-project.ps1   Windows OpenCode project installer
scripts/planflow-loop.sh               Fresh-process loop for long runs
scripts/planflow-loop.ps1              Windows fresh-process loop for long runs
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
