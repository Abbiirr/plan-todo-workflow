# Install Plan Todo Workflow

This repository is designed to be a single marketplace/plugin repo for Codex, Claude Code, Puku, and OpenCode. Marketplace installers use `plugins/plan-todo-workflow/`.

## Codex

Add the marketplace from GitHub:

```bash
codex plugin marketplace add Abbiirr/plan-todo-workflow
codex plugin add plan-todo-workflow@plan-todo-workflow
```

For local testing from this repo:

```bash
codex plugin marketplace add .
codex plugin add plan-todo-workflow@plan-todo-workflow
```

After installing, start a new Codex session and ask for one of the modes:

```text
Use plan-todo-workflow setup mode.
Use plan-todo-workflow research mode.
Use plan-todo-workflow implement mode.
```

## Claude Code

Add the marketplace from GitHub:

```bash
claude plugin marketplace add Abbiirr/plan-todo-workflow
claude plugin install plan-todo-workflow@plan-todo-workflow
```

For local testing from this repo:

```bash
claude plugin marketplace add .
claude plugin install plan-todo-workflow@plan-todo-workflow
```

Then invoke:

```text
/plan-todo-workflow:setup
/plan-todo-workflow:research
/plan-todo-workflow:implement
```

## Puku

Puku validates the `.puku-plugin/plugin.json` manifest and the bundled `.puku-plugin/marketplace.json`.

```bash
puku-cli plugin marketplace add Abbiirr/plan-todo-workflow
puku-cli plugin install plan-todo-workflow@plan-todo-workflow
```

For local testing from this repo:

```bash
puku-cli plugin marketplace add .
puku-cli plugin install plan-todo-workflow@plan-todo-workflow
```

Direct development loading also works:

```bash
puku-cli --plugin-dir /path/to/plan-todo-workflow/plugins/plan-todo-workflow
```

Current local test note: `puku-cli plugin marketplace add /path/to/repo` failed on this machine before reading the manifest with `Failed to parse marketplace file at undefined`. Direct `--plugin-dir` loading and `puku-cli plugin validate` both pass.

## OpenCode

OpenCode does not use the Codex/Claude marketplace manifests. Use the bundled OpenCode config or copy the settings into your project.

Project-local config:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "plugin": ["./opencode/plan-todo-workflow.ts"],
  "command": {
    "setup": {
      "description": "Plan Todo Workflow setup mode",
      "template": "Use Plan Todo Workflow setup mode."
    },
    "research": {
      "description": "Plan Todo Workflow research mode",
      "template": "Use Plan Todo Workflow research mode."
    },
    "implement": {
      "description": "Plan Todo Workflow implement mode",
      "template": "Use Plan Todo Workflow implement mode."
    }
  }
}
```

This repo already includes `.opencode/opencode.json` for local smoke testing. Marketplace installs for Codex/Claude/Puku do not configure OpenCode automatically.
