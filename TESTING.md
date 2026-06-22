# Testing

## Task 1

Criteria:

- Plugin manifests are valid JSON.
- Marketplace manifests are valid JSON.
- The shared workflow script can create, research, inspect, validate, and emit mode prompts.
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
tmp_dir=$(mktemp -d)
./bin/planflow --root "$tmp_dir" research
test -s "$tmp_dir/temp-research/context-summary.md"
./bin/planflow --root "$tmp_dir" checkpoint
test -s "$tmp_dir/.planflow/HANDOFF.md"
rm -rf "$tmp_dir"
./bin/planflow prompt setup
./bin/planflow prompt research
./bin/planflow prompt implement
```

Windows smoke:

```powershell
python -m json.tool .codex-plugin/plugin.json > $null
.\bin\planflow.cmd status
.\bin\planflow.cmd validate
$tmpDir = New-Item -ItemType Directory -Path ([System.IO.Path]::Combine([System.IO.Path]::GetTempPath(), [System.IO.Path]::GetRandomFileName()))
.\bin\planflow.cmd --root $tmpDir.FullName research
Test-Path "$($tmpDir.FullName)\temp-research\context-summary.md"
.\bin\planflow.cmd --root $tmpDir.FullName checkpoint
Test-Path "$($tmpDir.FullName)\.planflow\HANDOFF.md"
Remove-Item -LiteralPath $tmpDir.FullName -Recurse -Force
.\bin\planflow.cmd prompt setup
```
