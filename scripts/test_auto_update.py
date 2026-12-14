from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import auto_update
from install import build_managed_block


class AutoUpdateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="standards with spaces ")
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve()
        self.home = self.folder / "fixture home"
        self.control = auto_update.control_dir(self.home)
        self.baseline = self.folder / "installed baseline"
        self.source(self.baseline, "Old")
        self.codex_rules = self.home / ".codex" / "AGENTS.md"
        self.claude_rules = self.home / ".claude" / "CLAUDE.md"
        self.claude_settings = self.home / ".claude" / "settings.json"
        self.plugin = self.home / ".gemini" / "config" / "plugins" / "agent-standards"
        self.personal_prefix = b"Personal before.\r\n\r\n"
        self.personal_suffix = b"\r\nPersonal after. \r\n\r\n"
        for rules in (self.codex_rules, self.claude_rules):
            self.write(
                rules,
                self.personal_prefix
                + build_managed_block("Old rules").encode().replace(b"\n", b"\r\n").rstrip(b"\r\n")
                + self.personal_suffix,
            )
            self.write(rules.parent / "skills" / "example" / "SKILL.md", b"# Old skill\n")
        for name, data in auto_update._sources(self.baseline).items():
            self.write(self.plugin / name, data)
        self.user_settings = {
            "permissions": {"allow": ["Read"]},
            "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "other"}]}]},
        }
        self.write(self.claude_settings, json.dumps(self.user_settings).encode())

    @staticmethod
    def write(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def source(self, path, version, *, new_skill=False):
        self.write(path / "rules" / "AGENTS.md", f"{version} rules\n".encode())
        self.write(path / "rules" / "upstream-prs.md", f"{version} upstream\n".encode())
        self.write(path / "skills" / "example" / "SKILL.md", f"# {version} skill\n".encode())
        if new_skill:
            self.write(path / "skills" / "new-skill" / "SKILL.md", b"# New skill\n")
        self.write(path / "skills" / "example" / "unknown.py", b"raise RuntimeError\n")
        self.write(path / "scripts" / "auto_update.py", b"raise RuntimeError\n")

    def enable(self, *agents):
        auto_update.enable(self.control, self.home, True, agents, self.baseline)

    def fake_latest(self, version, revision, **kwargs):
        def stage(current, destination):
            self.assertFalse(destination.exists())
            self.source(destination, version, **kwargs)
            return revision

        return stage

    def test_verified_update_preserves_personal_bytes_and_unowned_files(self):
        self.enable("claude", "codex", "antigravity")
        companion = self.codex_rules.parent / "skills" / "tdd" / "SKILL.md"
        extra = self.codex_rules.parent / "skills" / "example" / "notes.txt"
        self.write(companion, b"Companion")
        self.write(extra, b"Personal")
        installed_scripts = (self.control / "auto_update.py").read_bytes()
        with patch(
            "verified_source.latest", side_effect=self.fake_latest("New", "a" * 40, new_skill=True)
        ) as latest:
            self.assertIn("Updated", auto_update.check(self.control))
            self.assertIn("past 24 hours", auto_update.check(self.control))
        latest.assert_called_once()
        for rule in (self.codex_rules, self.claude_rules):
            self.assertEqual(
                rule.read_bytes(),
                self.personal_prefix
                + build_managed_block("New rules").encode().replace(b"\n", b"\r\n").rstrip(b"\r\n")
                + self.personal_suffix,
            )
        self.assertEqual((self.plugin / auto_update._UPSTREAM).read_bytes(), b"New upstream\n")
        self.assertEqual((self.control / "auto_update.py").read_bytes(), installed_scripts)
        self.assertTrue((self.codex_rules.parent / "skills" / "new-skill" / "SKILL.md").is_file())
        self.assertFalse((extra.parent / "unknown.py").exists())
        self.assertEqual(extra.read_bytes(), b"Personal")
        self.assertEqual(companion.read_bytes(), b"Companion")

    def test_update_refuses_local_edits_before_writing_any_managed_content(self):
        self.enable("codex")
        skill = self.codex_rules.parent / "skills" / "example" / "SKILL.md"
        self.write(skill, b"Local edit")
        baseline = self.codex_rules.read_bytes()
        with patch("verified_source.latest", side_effect=self.fake_latest("New", "a" * 40)):
            with self.assertRaisesRegex(ValueError, "local edits"):
                auto_update.check(self.control, force=True)
        self.assertEqual(skill.read_bytes(), b"Local edit")
        self.assertEqual(self.codex_rules.read_bytes(), baseline)

    def test_new_skill_does_not_use_existing_unmanaged_directory(self):
        self.enable("codex")
        personal = self.codex_rules.parent / "skills" / "new-skill" / "notes.txt"
        self.write(personal, b"Personal")
        with patch(
            "verified_source.latest", side_effect=self.fake_latest("New", "a" * 40, new_skill=True)
        ):
            with self.assertRaisesRegex(ValueError, "Unmanaged skill directory"):
                auto_update.check(self.control)
        self.assertEqual(personal.read_bytes(), b"Personal")
        self.assertFalse((personal.parent / "SKILL.md").exists())

    def test_interrupted_update_can_use_a_newer_candidate(self):
        self.enable("codex")
        skill = self.codex_rules.parent / "skills" / "example" / "SKILL.md"
        original_atomic = auto_update._atomic

        def interrupt(target, data):
            if target == skill:
                raise OSError("simulated interruption")
            return original_atomic(target, data)

        with (
            patch("verified_source.latest", side_effect=self.fake_latest("First", "a" * 40)),
            patch.object(auto_update, "_atomic", side_effect=interrupt),
        ):
            with self.assertRaisesRegex(OSError, "simulated interruption"):
                auto_update.check(self.control)
        self.assertIn(b"First rules", self.codex_rules.read_bytes())
        self.assertEqual(skill.read_bytes(), b"# Old skill\n")
        with patch("verified_source.latest", side_effect=self.fake_latest("Final", "b" * 40)):
            self.assertIn("Updated", auto_update.check(self.control, force=True))
        self.assertIn(b"Final rules", self.codex_rules.read_bytes())
        self.assertEqual(skill.read_bytes(), b"# Final skill\n")

    def test_offline_lock_and_failure_cadence(self):
        self.enable("codex")
        with patch("verified_source.latest", side_effect=RuntimeError("offline")) as latest:
            self.assertIn("Offline", auto_update.check(self.control, force=True, offline=True))
            with auto_update._lock(self.control) as acquired:
                self.assertTrue(acquired)
                self.assertIn("already in progress", auto_update.check(self.control))
            latest.assert_not_called()
            with self.assertRaisesRegex(RuntimeError, "offline"):
                auto_update.check(self.control)
            self.assertIn("past 24 hours", auto_update.check(self.control))
            self.assertEqual(latest.call_count, 1)
            with self.assertRaisesRegex(RuntimeError, "offline"):
                auto_update.check(self.control, force=True)
            self.assertEqual(latest.call_count, 2)

    def test_hook_and_launcher_work_in_isolated_python_and_other_directory(self):
        self.enable("claude")
        settings = json.loads(self.claude_settings.read_bytes())
        hook = settings["hooks"]["SessionStart"][-1]["hooks"][0]
        self.assertEqual(hook["args"][0], "-I")
        hostile = self.folder / "workspace"
        self.write(hostile / "install.py", b"raise RuntimeError('wrong module')\n")
        self.write(hostile / "verified_source.py", b"raise RuntimeError('wrong module')\n")
        self.write(
            self.control / "verified_source.py",
            b"def latest(current, destination):\n    raise RuntimeError('expected unavailable source')\n",
        )
        env = {**os.environ, "PYTHONPATH": str(hostile)}
        shell = subprocess.run(
            [hook["command"], *hook["args"]], cwd=hostile, env=env, capture_output=True, check=False
        )
        self.assertEqual((shell.returncode, shell.stdout, shell.stderr), (0, b"", b""))
        self.assertIn("last_attempt", json.loads((self.control / "settings.json").read_bytes()))
        child = subprocess.run(
            [
                hook["command"],
                "-I",
                str(self.control / "auto_update.py"),
                "--home",
                str(self.home),
                "run",
                "--offline",
                "--",
                sys.executable,
                "-c",
                "raise SystemExit(7)",
            ],
            cwd=hostile,
            env=env,
            capture_output=True,
            check=False,
        )
        self.assertEqual(child.returncode, 7, child.stderr)

    def test_disable_preserves_existing_hooks_and_updated_rules(self):
        self.enable("claude", "codex")
        auto_update.disable(self.control, ["claude"])
        self.assertEqual(json.loads(self.claude_settings.read_bytes()), self.user_settings)
        self.assertTrue((self.control / "settings.json").is_file())
        auto_update.disable(self.control)
        self.assertEqual(auto_update.check(self.control), "Auto-update is disabled.")
        self.assertIn(b"Old rules", self.claude_rules.read_bytes())


if __name__ == "__main__":
    unittest.main()
