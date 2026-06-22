# Testing

## Task 1

Criteria:

- Plugin manifests are valid JSON.
- Marketplace manifests are valid JSON.
- The shared workflow script can create, inspect, validate, and emit mode prompts.
- Codex, Puku, and OpenCode CLIs can be invoked against the package without structural errors.

Closing gate:

```bash
python3 -m json.tool .codex-plugin/plugin.json >/dev/null
python3 -m json.tool .claude-plugin/plugin.json >/dev/null
python3 -m json.tool .puku-plugin/plugin.json >/dev/null
python3 -m json.tool .agents/plugins/marketplace.json >/dev/null
python3 -m json.tool .claude-plugin/marketplace.json >/dev/null
python3 -m json.tool .puku-plugin/marketplace.json >/dev/null
./bin/planflow status
./bin/planflow validate
./bin/planflow prompt setup
./bin/planflow prompt research
./bin/planflow prompt implement
```
