"""Check how sync_repo_rules.py edits AGENTS.md and CLAUDE.md."""

from __future__ import annotations

import unittest

from sync_repo_rules import END, START, TEMPLATE, with_import, with_rules


class SyncRepoRulesTest(unittest.TestCase):
    def test_creates_a_file_with_the_template(self) -> None:
        text = with_rules("", TEMPLATE.read_text(encoding="utf-8"))
        self.assertTrue(text.startswith("# Instructions for agents\n\n" + START))
        self.assertIn("## Report and fix defects that you encounter", text)
        self.assertTrue(text.endswith(END + "\n"))

    def test_appends_and_keeps_the_existing_text(self) -> None:
        self.assertEqual(
            with_rules("# Rules\n\nA.\n", "S"), f"# Rules\n\nA.\n\n{START}\nS\n{END}\n"
        )

    def test_second_run_changes_nothing(self) -> None:
        once = with_rules("# Rules\n", r"S \1")
        self.assertEqual(with_rules(once, r"S \1"), once)

    def test_replaces_only_the_section(self) -> None:
        old = f"# Rules\n\n{START}\nold\n{END}\n\n## After\n"
        self.assertEqual(with_rules(old, "new"), f"# Rules\n\n{START}\nnew\n{END}\n\n## After\n")

    def test_keeps_windows_line_endings(self) -> None:
        text = with_rules("# Rules\r\n", "A\nB")
        self.assertNotIn("\n", text.replace("\r\n", ""))

    def test_imports_agents_only_into_an_existing_claude_file(self) -> None:
        self.assertEqual(with_import(""), "")
        self.assertEqual(with_import("See AGENTS.md.\n"), "See AGENTS.md.\n")
        self.assertEqual(with_import("# Claude\n"), "# Claude\n\n@AGENTS.md\n")


if __name__ == "__main__":
    unittest.main()
