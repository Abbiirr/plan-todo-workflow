from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
import os
import shutil
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLANFLOW = ROOT / "scripts" / "planflow.py"


class PlanflowResearchTests(unittest.TestCase):
    def run_planflow(self, *args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(PLANFLOW), "--root", str(cwd), *args],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def test_research_creates_workflow_docs_and_research_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            result = self.run_planflow("research", cwd=root)

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((root / "PLAN.md").exists())
            self.assertTrue((root / "TODO.md").exists())
            self.assertTrue((root / "TESTING.md").exists())

            research_dir = root / "temp-research"
            self.assertTrue(research_dir.is_dir())
            for filename in (
                "README.md",
                "research-log.md",
                "assumptions.md",
                "web-searches.md",
                "context-summary.md",
            ):
                path = research_dir / filename
                self.assertTrue(path.exists(), filename)
                self.assertTrue(path.read_text(encoding="utf-8").strip(), filename)

            self.assertIn("research context:", result.stdout)

    def test_checkpoint_writes_compact_handoff_for_fresh_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.run_planflow("research", cwd=root)

            result = self.run_planflow("checkpoint", cwd=root)

            self.assertEqual(result.returncode, 0, result.stderr)
            handoff = root / ".planflow" / "HANDOFF.md"
            self.assertTrue(handoff.exists())
            text = handoff.read_text(encoding="utf-8")
            self.assertIn("# Planflow Handoff", text)
            self.assertIn("Next Open TODO", text)
            self.assertIn("Fresh Context Prompt", text)
            self.assertNotIn("/compact", text)
            self.assertIn("checkpoint:", result.stdout)


class PackageCommandTests(unittest.TestCase):
    def test_claude_and_puku_commands_are_namespaced(self) -> None:
        commands = ROOT / "commands"
        for command in (
            "plan-todo-setup",
            "plan-todo-research",
            "plan-todo-implement",
            "plan-todo-checkpoint",
        ):
            self.assertTrue((commands / f"{command}.toml").exists(), command)

        for skill in (
            "plan-todo-setup",
            "plan-todo-research",
            "plan-todo-implement",
            "plan-todo-checkpoint",
        ):
            self.assertTrue((ROOT / "skills" / skill / "SKILL.md").exists(), skill)

        for bare_skill in ("setup", "research", "implement", "checkpoint"):
            self.assertFalse((ROOT / "skills" / bare_skill).exists(), bare_skill)

        for manifest in (
            ROOT / ".claude-plugin" / "plugin.json",
            ROOT / ".puku-plugin" / "plugin.json",
        ):
            self.assertNotIn('"skills"', manifest.read_text(encoding="utf-8"))

    def test_windows_entrypoints_exist(self) -> None:
        for path in (
            ROOT / "bin" / "planflow.cmd",
            ROOT / "bin" / "planflow.ps1",
            ROOT / "scripts" / "install-opencode-project.ps1",
            ROOT / "scripts" / "planflow-loop.ps1",
        ):
            self.assertTrue(path.exists(), str(path))

    @unittest.skipIf(shutil.which("powershell") is None, "PowerShell is required for the Windows loop smoke")
    def test_powershell_loop_uses_plugin_helper_for_external_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "PLAN.md").write_text("# Plan\n\n## Approach\nExternal loop smoke.\n", encoding="utf-8")
            (root / "TODO.md").write_text(
                "# Todo\n\n- [x] Done. Reference: PLAN.md#approach. Gate: TESTING.md#task-1.\n",
                encoding="utf-8",
            )
            (root / "TESTING.md").write_text("# Testing\n\n## Task 1\n\nClosing gate: done.\n", encoding="utf-8")

            result = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(ROOT / "scripts" / "planflow-loop.ps1"),
                    "-Agent",
                    "opencode",
                    "-Root",
                    str(root),
                    "-MaxIterations",
                    "1",
                ],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("no open TODO items remain", result.stdout)
            self.assertIn("planflow-loop: run summary", result.stdout)
            self.assertIn("workers launched: 0", result.stdout)
            self.assertTrue((root / ".planflow" / "HANDOFF.md").exists())
            runlog = root / ".planflow" / "RUNLOG.jsonl"
            self.assertTrue(runlog.exists())
            entries = [json.loads(line) for line in runlog.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(entries[-1]["event"], "summary")
            self.assertEqual(entries[-1]["workers_launched"], 0)
            self.assertEqual(entries[-1]["todos"]["open_final"], 0)
            self.assertFalse((root / "bin" / "planflow.cmd").exists())
            self.assertFalse((root / "scripts" / "planflow.py").exists())

    @unittest.skipIf(shutil.which("powershell") is None, "PowerShell is required for the Windows loop smoke")
    def test_powershell_loop_records_context_numbers_for_fresh_opencode_workers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "target"
            fake_bin = Path(tmp) / "bin"
            root.mkdir()
            fake_bin.mkdir()
            (root / "PLAN.md").write_text("# Plan\n\n## Approach\nExternal loop smoke.\n", encoding="utf-8")
            (root / "TODO.md").write_text(
                "# Todo\n\n"
                "- [ ] First task. Reference: PLAN.md#approach. Gate: TESTING.md#task-1.\n"
                "- [ ] Second task. Reference: PLAN.md#approach. Gate: TESTING.md#task-2.\n",
                encoding="utf-8",
            )
            (root / "TESTING.md").write_text(
                "# Testing\n\n## Task 1\n\nClosing gate: fake.\n\n## Task 2\n\nClosing gate: fake.\n",
                encoding="utf-8",
            )
            (fake_bin / "opencode.ps1").write_text(
                r"""
$RootDir = ''
for ($i = 0; $i -lt $args.Count; $i++) {
    if ($args[$i] -eq '--dir') {
        $RootDir = $args[$i + 1]
    }
}
if (-not $RootDir) {
    Write-Error 'missing --dir'
    exit 2
}
$Prompt = if ($args.Count -gt 0) { $args[$args.Count - 1] } else { '' }
$HashBytes = [Security.Cryptography.SHA256]::Create().ComputeHash([Text.Encoding]::UTF8.GetBytes($Prompt))
$PromptHash = [BitConverter]::ToString($HashBytes).Replace('-', '').ToLowerInvariant()
$TodoPath = Join-Path $RootDir 'TODO.md'
$Lines = Get-Content -Path $TodoPath
for ($i = 0; $i -lt $Lines.Count; $i++) {
    if ($Lines[$i] -match '^\s*-\s+\[ \]') {
        $Lines[$i] = $Lines[$i] -replace '\[ \]', '[x]'
        break
    }
}
Set-Content -Path $TodoPath -Value $Lines -Encoding UTF8
$Entry = [ordered]@{
    pid = $PID
    prompt_chars = $Prompt.Length
    prompt_sha256 = $PromptHash
    uses_continue = (($args -contains '--continue') -or ($args -contains '--session'))
}
$Entry | ConvertTo-Json -Compress | Add-Content -Path (Join-Path $RootDir 'fake-opencode.jsonl') -Encoding UTF8
exit 0
""".lstrip(),
                encoding="utf-8",
            )

            env = os.environ.copy()
            env["PATH"] = f"{fake_bin}{os.pathsep}{env.get('PATH', '')}"
            result = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(ROOT / "scripts" / "planflow-loop.ps1"),
                    "-Agent",
                    "opencode",
                    "-Root",
                    str(root),
                    "-MaxIterations",
                    "5",
                ],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
                env=env,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("workers launched: 2", result.stdout)
            self.assertIn("resume/session flags used: no", result.stdout)
            self.assertIn("actual tokens: unavailable", result.stdout)
            todo_text = (root / "TODO.md").read_text(encoding="utf-8")
            self.assertEqual(todo_text.count("- [x]"), 2)

            entries = [
                json.loads(line)
                for line in (root / ".planflow" / "RUNLOG.jsonl").read_text(encoding="utf-8").splitlines()
            ]
            workers = [entry for entry in entries if entry["event"] == "worker"]
            summaries = [entry for entry in entries if entry["event"] == "summary"]
            self.assertEqual(len(workers), 2)
            self.assertTrue(summaries)
            self.assertEqual(summaries[-1]["workers_launched"], 2)
            self.assertEqual(summaries[-1]["todos"]["open_start"], 2)
            self.assertEqual(summaries[-1]["todos"]["open_final"], 0)
            self.assertFalse(any(worker["resume_flags_used"] for worker in workers))
            self.assertEqual({worker["prompt"]["sha256"] for worker in workers}, {workers[0]["prompt"]["sha256"]})
            self.assertGreater(workers[0]["prompt"]["chars"], 100)
            self.assertIsNone(workers[0]["tokens"]["total"])
            self.assertGreater(summaries[-1]["tracked_reload_token_estimate"], 0)

    @unittest.skipIf(os.name == "nt" or shutil.which("sh") is None, "POSIX shell loop smoke")
    def test_shell_loop_uses_plugin_helper_for_external_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "PLAN.md").write_text("# Plan\n\n## Approach\nExternal loop smoke.\n", encoding="utf-8")
            (root / "TODO.md").write_text(
                "# Todo\n\n- [x] Done. Reference: PLAN.md#approach. Gate: TESTING.md#task-1.\n",
                encoding="utf-8",
            )
            (root / "TESTING.md").write_text("# Testing\n\n## Task 1\n\nClosing gate: done.\n", encoding="utf-8")

            result = subprocess.run(
                [
                    "sh",
                    str(ROOT / "scripts" / "planflow-loop.sh"),
                    "--agent",
                    "opencode",
                    "--root",
                    str(root),
                    "--max-iterations",
                    "1",
                ],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("no open TODO items remain", result.stdout)
            self.assertTrue((root / ".planflow" / "HANDOFF.md").exists())


if __name__ == "__main__":
    unittest.main()
