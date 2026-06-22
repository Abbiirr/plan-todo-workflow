#!/usr/bin/env python3
"""Validate marketplace packaging for Plan Todo Workflow."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLUGIN_NAME = "plan-todo-workflow"
DIST = ROOT / "plugins" / PLUGIN_NAME
SKILLS = ("setup", "research", "implement")


def fail(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def load_json(path: Path) -> dict:
    try:
        with path.open(encoding="utf-8") as handle:
            payload = json.load(handle)
    except FileNotFoundError:
        fail(f"missing file: {path.relative_to(ROOT)}")
    except json.JSONDecodeError as exc:
        fail(f"invalid JSON in {path.relative_to(ROOT)}: {exc}")
    if not isinstance(payload, dict):
        fail(f"{path.relative_to(ROOT)} must contain a JSON object")
    return payload


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def validate_manifest(path: Path) -> dict:
    payload = load_json(path)
    if payload.get("name") != PLUGIN_NAME:
        fail(f"{rel(path)} name must be {PLUGIN_NAME}")
    version = payload.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        fail(f"{rel(path)} version must be strict semver")
    if not payload.get("description"):
        fail(f"{rel(path)} must include description")
    return payload


def validate_skill(path: Path, expected_name: str) -> None:
    if not path.exists():
        fail(f"missing skill file: {rel(path)}")
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        fail(f"{rel(path)} must start with YAML frontmatter")
    try:
        frontmatter = text.split("---\n", 2)[1]
    except IndexError:
        fail(f"{rel(path)} has malformed frontmatter")
    if f"name: {expected_name}" not in frontmatter:
        fail(f"{rel(path)} frontmatter must include name: {expected_name}")
    if "description:" not in frontmatter:
        fail(f"{rel(path)} frontmatter must include description")


def validate_codex_marketplace() -> None:
    path = ROOT / ".agents" / "plugins" / "marketplace.json"
    payload = load_json(path)
    if payload.get("name") != PLUGIN_NAME:
        fail(f"{rel(path)} marketplace name must be {PLUGIN_NAME}")
    plugins = payload.get("plugins")
    if not isinstance(plugins, list) or len(plugins) != 1:
        fail(f"{rel(path)} must contain exactly one plugin")
    entry = plugins[0]
    if entry.get("name") != PLUGIN_NAME:
        fail(f"{rel(path)} plugin entry name must be {PLUGIN_NAME}")
    source = entry.get("source")
    if source != {"source": "local", "path": f"./plugins/{PLUGIN_NAME}"}:
        fail(f"{rel(path)} source must point to ./plugins/{PLUGIN_NAME}")
    policy = entry.get("policy")
    if policy != {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}:
        fail(f"{rel(path)} policy is not the expected install/auth policy")


def validate_claude_like_marketplace(path: Path) -> None:
    payload = load_json(path)
    if payload.get("name") != PLUGIN_NAME:
        fail(f"{rel(path)} marketplace name must be {PLUGIN_NAME}")
    plugins = payload.get("plugins")
    if not isinstance(plugins, list) or len(plugins) != 1:
        fail(f"{rel(path)} must contain exactly one plugin")
    entry = plugins[0]
    if entry.get("name") != PLUGIN_NAME:
        fail(f"{rel(path)} plugin entry name must be {PLUGIN_NAME}")
    if entry.get("source") != f"./plugins/{PLUGIN_NAME}":
        fail(f"{rel(path)} source must point to ./plugins/{PLUGIN_NAME}")


def validate_dist_copy() -> None:
    if not DIST.is_dir():
        fail(f"missing distribution directory: {rel(DIST)}")
    forbidden = (
        DIST / ".claude-plugin" / "marketplace.json",
        DIST / ".puku-plugin" / "marketplace.json",
        DIST / "scripts" / "sync-plugin-copy.sh",
        DIST / "scripts" / "validate-package.py",
    )
    for path in forbidden:
        if path.exists():
            fail(f"distribution plugin must not include maintenance-only file: {rel(path)}")

    root_files = [
        ".codex-plugin/plugin.json",
        ".claude-plugin/plugin.json",
        ".puku-plugin/plugin.json",
        "README.md",
        "package.json",
    ]
    for file_name in root_files:
        root_path = ROOT / file_name
        dist_path = DIST / file_name
        if root_path.read_text(encoding="utf-8") != dist_path.read_text(encoding="utf-8"):
            fail(f"distribution copy out of sync: {file_name}")

    for skill in SKILLS:
        root_skill = ROOT / "skills" / skill / "SKILL.md"
        dist_skill = DIST / "skills" / skill / "SKILL.md"
        if root_skill.read_text(encoding="utf-8") != dist_skill.read_text(encoding="utf-8"):
            fail(f"distribution skill out of sync: {skill}")


def validate_open_code() -> None:
    config = load_json(ROOT / ".opencode" / "opencode.json")
    plugins = config.get("plugin")
    if plugins != ["../opencode/plan-todo-workflow.ts"]:
        fail(".opencode/opencode.json must load ../opencode/plan-todo-workflow.ts")
    for command in SKILLS:
        path = ROOT / ".opencode" / "commands" / f"{command}.md"
        if not path.exists():
            fail(f"missing OpenCode command: {rel(path)}")
        if f"Plan Todo Workflow {command} mode" not in path.read_text(encoding="utf-8"):
            fail(f"OpenCode command {command} does not describe its workflow mode")


def main() -> int:
    manifests = [
        validate_manifest(ROOT / ".codex-plugin" / "plugin.json"),
        validate_manifest(ROOT / ".claude-plugin" / "plugin.json"),
        validate_manifest(ROOT / ".puku-plugin" / "plugin.json"),
        validate_manifest(DIST / ".codex-plugin" / "plugin.json"),
        validate_manifest(DIST / ".claude-plugin" / "plugin.json"),
        validate_manifest(DIST / ".puku-plugin" / "plugin.json"),
    ]
    versions = {manifest["version"] for manifest in manifests}
    if len(versions) != 1:
        fail(f"plugin manifest versions differ: {sorted(versions)}")

    package_json = load_json(ROOT / "package.json")
    if package_json.get("version") not in versions:
        fail("package.json version must match plugin manifests")

    for skill in SKILLS:
        validate_skill(ROOT / "skills" / skill / "SKILL.md", skill)
        validate_skill(DIST / "skills" / skill / "SKILL.md", skill)

    validate_codex_marketplace()
    validate_claude_like_marketplace(ROOT / ".claude-plugin" / "marketplace.json")
    validate_claude_like_marketplace(ROOT / ".puku-plugin" / "marketplace.json")
    validate_dist_copy()
    validate_open_code()

    for executable in (ROOT / "bin" / "planflow", ROOT / "scripts" / "sync-plugin-copy.sh"):
        if not os.access(executable, os.X_OK):
            fail(f"expected executable bit on {rel(executable)}")

    print("package validation: passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
