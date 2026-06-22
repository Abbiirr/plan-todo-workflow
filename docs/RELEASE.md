# Release Checklist

1. Update versions in:
   - `.codex-plugin/plugin.json`
   - `.claude-plugin/plugin.json`
   - `.puku-plugin/plugin.json`
   - `.claude-plugin/marketplace.json`
   - `.puku-plugin/marketplace.json`
   - `package.json`
2. Sync the installable marketplace copy:

```bash
./scripts/sync-plugin-copy.sh
```

3. Run validation:

```bash
python3 -m json.tool .codex-plugin/plugin.json >/dev/null
python3 -m json.tool .claude-plugin/plugin.json >/dev/null
python3 -m json.tool .puku-plugin/plugin.json >/dev/null
python3 -m json.tool .agents/plugins/marketplace.json >/dev/null
python3 -m json.tool .claude-plugin/marketplace.json >/dev/null
python3 -m json.tool .puku-plugin/marketplace.json >/dev/null
python3 -m unittest discover -s tests -v
./bin/planflow validate
sh -n scripts/planflow-loop.sh
pwsh -NoProfile -File scripts/planflow-loop.ps1 -Agent codex -MaxIterations 0
puku-cli plugin validate .
python3 /home/bs01763/.codex/skills/.system/plugin-creator/scripts/validate_plugin.py .
```

4. Smoke-test local loading:

```bash
puku-cli --plugin-dir "$PWD" -p '/plan-todo-setup
Reply only with PUKU_OK.' --tools '' --no-session-persistence --max-budget-usd 0.02
puku-cli --plugin-dir "$PWD/plugins/plan-todo-workflow" -p '/plan-todo-setup
Reply only with PUKU_DIST_OK.' --tools '' --no-session-persistence --max-budget-usd 0.02
opencode run --dir "$PWD" --command setup 'Reply only with OPENCODE_OK.'
```

5. Test Codex marketplace install with an isolated `CODEX_HOME`:

```bash
tmp_home=$(mktemp -d)
CODEX_HOME="$tmp_home" codex plugin marketplace add "$PWD" --json
CODEX_HOME="$tmp_home" codex plugin list
CODEX_HOME="$tmp_home" codex plugin add plan-todo-workflow@plan-todo-workflow --json
rm -rf "$tmp_home"
```

6. Commit, tag, and push:

```bash
git add .
git commit -m "Release v0.1.0"
git tag v0.1.0
git push origin main --tags
```

7. Verify GitHub install paths:

```bash
codex plugin marketplace add Abbiirr/plan-todo-workflow --ref v0.1.0
```

Puku marketplace install should be retried after confirming the local marketplace add bug is resolved. Until then, validate and test the direct plugin-dir path.

Claude Code should be tested manually by the maintainer:

```bash
claude plugin marketplace add Abbiirr/plan-todo-workflow
claude plugin install plan-todo-workflow@plan-todo-workflow
```
