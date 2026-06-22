# Plan

## Goal

Package the PLAN.md, TODO.md, and TESTING.md workflow as a portable plugin that can guide long-running coding agents through setup, research, and implementation modes.

## Context And References

- Codex plugin manifest lives in `.codex-plugin/plugin.json`.
- Installable plugin copy lives in `plugins/plan-todo-workflow/`.
- Codex marketplace manifest lives in `.agents/plugins/marketplace.json`.
- Claude Code plugin manifest lives in `.claude-plugin/plugin.json`.
- Claude Code marketplace manifest lives in `.claude-plugin/marketplace.json`.
- Puku plugin manifest lives in `.puku-plugin/plugin.json`.
- Puku marketplace manifest lives in `.puku-plugin/marketplace.json`.
- Claude Code plugin components live at the plugin root, with skills under `skills/`.
- OpenCode plugins are TypeScript modules and can expose tools through `@opencode-ai/plugin`.

## Approach

1. Keep all workflow logic in `scripts/planflow.py` so every host can use the same behavior.
2. Make `research` the deep context-building phase that creates or updates `PLAN.md`, `TODO.md`, `TESTING.md`, and `temp-research/`.
3. Expose `setup`, `research`, and `implement` as skill directories for Codex, Claude Code, and Puku.
4. Expose the same modes as OpenCode tools in `opencode/plan-todo-workflow.ts`.
5. Publish repo-level marketplace manifests so users can add the GitHub repo as a marketplace.
6. Keep this first version local and dependency-light.

## Risks And Decisions

- Claude Code testing is intentionally left to the user.
- OpenCode has a different plugin model than Codex and Claude Code, so it gets a TypeScript module instead of a `.claude-plugin` style manifest.
- TODO items should not be marked complete until their `TESTING.md` gate has passing evidence.
- Marketplace manifests point to `plugins/plan-todo-workflow/` to match the standard plugin marketplace layout.
- `temp-research/` should hold compact durable research artifacts, not private chain-of-thought.
