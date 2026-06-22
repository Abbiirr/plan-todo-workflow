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
/plan-todo-setup
/plan-todo-research
/plan-todo-implement
/plan-todo-checkpoint
```

## OpenCode

Use a checkout of this repo and point OpenCode at the plugin module from the target project's `.opencode/opencode.json`:

From the target project:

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

Run from the target project:

```bash
opencode
```

TUI modes, typed directly into the OpenCode input:

```text
/setup
/research
/implement
/checkpoint
```

Headless modes:

```bash
opencode run --command setup
opencode run --command research
opencode run --command implement
opencode run --command checkpoint
```

Use project-local config for reliable command resolution. Global command files are optional, but they are not the recommended install path.

## Puku

Puku uses the same slash commands as Claude Code. Inside an interactive Puku session:

```text
/plugin marketplace add /absolute/path/to/plan-todo-workflow/.puku-plugin/marketplace.json
/plugin install plan-todo-workflow@plan-todo-workflow
/reload-plugins
```

Direct one-off loading:

```bash
puku-cli --plugin-dir /absolute/path/to/plan-todo-workflow/plugins/plan-todo-workflow
```

Modes:

```text
/plan-todo-setup
/plan-todo-research
/plan-todo-implement
/plan-todo-checkpoint
```

Puku marketplace metadata is included and validates. Current local test note: `puku-cli plugin marketplace add /path/to/repo` failed on this machine before reading the manifest with `Failed to parse marketplace file at undefined`. Interactive `/plugin marketplace add /path/to/.puku-plugin/marketplace.json` works.

## Long Runs Without Context Burn

Do not run one giant session for hours. Use the loop script so each TODO item gets a fresh model context:

```bash
./scripts/planflow-loop.sh --agent puku --max-iterations 20
./scripts/planflow-loop.sh --agent codex --max-iterations 20
./scripts/planflow-loop.sh --agent opencode --max-iterations 20
```

Windows PowerShell:

```powershell
.\scripts\planflow-loop.ps1 -Agent puku -MaxIterations 20
.\scripts\planflow-loop.ps1 -Agent codex -MaxIterations 20
.\scripts\planflow-loop.ps1 -Agent opencode -MaxIterations 20
```

Each iteration reads `.planflow/HANDOFF.md`, works one checklist item, checkpoints, exits, and starts the next iteration fresh.
