"""Check how sync_repo_rules.py edits AGENTS.md and CLAUDE.md."""

from __future__ import annotations

import argparse
import base64
import json
import unittest
from unittest import mock

import sync_repo_rules
from sync_repo_rules import BRANCH, END, START, TEMPLATE, GhError, with_import, with_rules


class FakeGitHub:
    """Hold the files of one repository per branch and answer the calls of the script."""

    def __init__(self, files: dict[str, str]) -> None:
        self.branches = {"main": dict(files)}
        self.pulls: list[dict[str, object]] = []

    def gh(self, *args: str, payload: dict[str, object] | None = None) -> str:
        path = args[-1].removeprefix("repos/o/r/")
        if path.startswith("contents/") and payload is None:
            name, ref = path.removeprefix("contents/").split("?ref=")
            if name not in self.branches[ref]:
                raise GhError("Not Found (HTTP 404)")
            content = base64.b64encode(self.branches[ref][name].encode()).decode()
            return json.dumps({"type": "file", "content": content, "sha": "old"})
        if path.startswith("contents/"):
            name = path.removeprefix("contents/")
            files = self.branches[str(payload["branch"])]
            assert ("sha" in payload) == (name in files)
            files[name] = base64.b64decode(str(payload["content"])).decode()
            return "{}"
        if path == "git/refs":
            if BRANCH in self.branches:
                raise GhError("Reference already exists (HTTP 422)")
            self.branches[BRANCH] = dict(self.branches["main"])
            return "{}"
        if path == "git/ref/heads/main":
            return json.dumps({"object": {"sha": "abc"}})
        if path.startswith("pulls") and payload is None:
            return json.dumps(self.pulls)
        if path == "pulls":
            self.pulls.append({"html_url": "url", "number": 1, **payload})
            return json.dumps(self.pulls[-1])
        if path == "issues/1/assignees":
            return "{}"
        raise AssertionError(args)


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


class SyncTest(unittest.TestCase):
    def run_sync(self, github: FakeGitHub, submit: bool) -> str:
        args = argparse.Namespace(submit=submit, header=None, footer=None, trailer="T: x")
        with mock.patch.object(sync_repo_rules, "gh", github.gh):
            return sync_repo_rules.sync("o/r", "main", "S", args)

    def test_preview_writes_nothing(self) -> None:
        github = FakeGitHub({"CLAUDE.md": "# Claude\n"})
        self.assertEqual(self.run_sync(github, False), "would change AGENTS.md, CLAUDE.md")
        self.assertEqual(list(github.branches), ["main"])

    def test_submits_once_and_resumes_an_interrupted_run(self) -> None:
        github = FakeGitHub({"AGENTS.md": "# Rules\n", "CLAUDE.md": "# Claude\n"})
        github.branches[BRANCH] = dict(github.branches["main"])
        self.assertEqual(self.run_sync(github, True), "opened: url")
        self.assertIn(START, github.branches[BRANCH]["AGENTS.md"])
        self.assertIn("@AGENTS.md", github.branches[BRANCH]["CLAUDE.md"])
        self.assertEqual(self.run_sync(github, True), "open already: url")
        self.assertEqual(len(github.pulls), 1)
        github.branches["main"] = github.branches[BRANCH]
        self.assertEqual(self.run_sync(github, True), "up to date")


if __name__ == "__main__":
    unittest.main()
