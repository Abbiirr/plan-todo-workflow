from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()
