"""Verify publication guidance as delivered in the plugin and standalone uploads."""

import re
import shlex
import tempfile
import unittest
import zipfile
from pathlib import Path

import build_bundles


class PublicationRulesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        destination = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        build_bundles.build(destination)
        cls.destination = destination

    def read(self, path):
        """Check parity with the standalone archive before testing the plugin copy."""
        with zipfile.ZipFile(self.destination / build_bundles.PLUGIN_ARCHIVE) as archive:
            data = archive.read(path)
        if path.startswith("skills/"):
            relative = path.removeprefix("skills/")
            standalone = relative.split("/")[0] + ".zip"
            with zipfile.ZipFile(self.destination / standalone) as archive:
                self.assertEqual(data, archive.read(relative))
        return data.decode("utf-8")

    def test_only_the_coordinator_can_submit_after_preview(self):
        skill = self.read("skills/oss-maintenance/SKILL.md")
        publication = skill.split("## Submission and follow-up", 1)[1]
        commands = re.findall(r"`python -m oss_sweep gate ([^`]+)`", publication)
        parsed = [shlex.split(cmd) for cmd in commands]
        self.assertEqual(
            [cmd[0] for cmd in parsed],
            ["authorize", "prepare", "audit", "check", "publish", "pause", "reconcile"],
        )
        self.assertEqual(
            parsed[0][1:], ["URL", "--consent", "COMMENT_URL", "--limit", "3", "--max-open", "3"]
        )
        patch = ["TASK", "--checkout", "CHECKOUT", "--head", "HEAD_SHA"]
        self.assertEqual(parsed[1][1:], patch)
        self.assertEqual(parsed[2][1:], patch)
        checked = [*patch, "--review", "REVIEW", "--evidence", "EVIDENCE"]
        self.assertEqual(parsed[3][1:], checked)
        self.assertEqual(parsed[4][1:], [*checked, "--plan", "PLAN"])
        self.assertLess(publication.index(commands[4]), publication.index("`--submit`"))
        self.assertIn("`gate reserve` and `pr-limit` are advisory", skill)
        self.assertIn("OSS Sweep consent v1", skill)
        self.assertIn("verification_sha256", skill)
        self.assertIn("separate demand URL", skill)
        self.assertIn("Post-merge checks", skill)
        self.assertNotIn("Have workers push", skill)

    def test_blind_audit_and_clean_evidence_reach_each_entry_point(self):
        for path in (
            "rules/AGENTS.md",
            "skills/operating-rules/SKILL.md",
            "skills/operating-rules/references/upstream-prs.md",
            "skills/oss-maintenance/SKILL.md",
        ):
            with self.subTest(path=path):
                guide = self.read(path)
                for term in (
                    "fresh",
                    "stateless",
                    "blind",
                    "gate audit",
                    "supersedes",
                    "local drafts",
                    "disposable Linux and Windows",
                    "clean_receipt",
                    "Never run untrusted code on the coordinator.",
                ):
                    self.assertIn(term, guide)

    def test_clean_run_command_and_receipt_fields(self):
        skill = self.read("skills/oss-maintenance/SKILL.md")
        commands = re.findall(r"`python -m oss_sweep.clean_run ([^`]+)`", skill)
        expected = (
            "--checkout CHECKOUT --base BASE --head HEAD --recipe RECIPE.json "
            "--output RECEIPT.json --trusted"
        )
        self.assertEqual([shlex.split(cmd) for cmd in commands], [expected.split()])
        for term in (
            "without credentials",
            "chat history",
            "evidence.runs.linux",
            "evidence.runs.windows",
            "logs_sha256",
        ):
            self.assertIn(term, skill)

    def test_campaign_defaults_reach_the_installed_rules(self):
        for path in (
            "rules/AGENTS.md",
            "skills/operating-rules/SKILL.md",
            "skills/oss-maintenance/SKILL.md",
        ):
            with self.subTest(path=path):
                guide = self.read(path)
                self.assertIn("three open PRs and three new PRs per repository per UTC day", guide)
                self.assertIn("lower upstream", guide)
                self.assertIn("10 new PRs", guide)

    def test_agent_discovery_preview_and_report_follow_up(self):
        skill = self.read("skills/oss-maintenance/SKILL.md")
        reporting, publication = skill.split("## Submission and follow-up", 1)
        commands = re.findall(r"`python -m oss_sweep gate ([^`]+)`", reporting)
        authorize = ["authorize", "URL", "--consent", "COMMENT_URL", "--scope"]
        self.assertEqual(
            [shlex.split(cmd) for cmd in commands],
            [
                ["permissions", "--verify"],
                [*authorize, "sweep-issues"],
                [*authorize, "sweep-auto-fixes"],
                ["issue", "--report", "REPORT.json"],
            ],
        )
        self.assertLess(reporting.index(commands[-1]), reporting.index("`--submit`"))
        for requirement in (
            "Only `verified`",
            "prior merges",
            "one new report per repository per UTC day",
            "human approval",
            "same live grant",
            "unchanged report",
            "no new discussion",
            "Stricter maintainer requests and project policies override this exception",
            "An AI agent found this bug.",
        ):
            self.assertIn(requirement, reporting)
        self.assertIn("An AI agent found this bug.", publication)

    def test_agent_issue_first_rule_reaches_each_entry_point(self):
        for path in (
            "rules/AGENTS.md",
            "skills/operating-rules/SKILL.md",
            "skills/operating-rules/references/upstream-prs.md",
            "skills/oss-maintenance/SKILL.md",
        ):
            with self.subTest(path=path):
                guide = self.read(path)
                self.assertIn("An AI agent found this bug.", guide)
                self.assertIn("gate issue", guide)
                self.assertIn("sweep-auto-fixes", guide)
                self.assertIn("reuse", guide.lower())
                self.assertIn("private", guide.lower())

    def test_issue_request_and_policy_refresh_are_separate_from_consent(self):
        skill = self.read("skills/oss-maintenance/SKILL.md")
        for requirement in (
            "OSS Sweep request v1 OWNER/REPO#42",
            "independent maintainer",
            "publisher opened the issue",
            "publication.example.json",
            "preserve its `identity`",
            "`demand_url`",
            "`policy_compliant`",
            "`independent_evidence_checked`",
            "`updated_at`",
            "`checked_at`",
            "invalidates the policy check",
        ):
            self.assertIn(requirement, skill)

    def test_evidence_and_policy_reach_each_entry_point(self):
        global_rules = self.read("rules/AGENTS.md").strip()
        routing = self.read("skills/operating-rules/SKILL.md")
        self.assertIn(global_rules, routing)
        self.assertIn("references/upstream-prs.md", routing)
        individual = self.read("skills/operating-rules/references/upstream-prs.md")
        self.assertEqual(
            individual.strip(),
            build_bundles.strip_frontmatter(self.read("rules/upstream-prs.md")).strip(),
        )
        for guide in (global_rules, individual):
            for requirement in (
                "demand",
                "consent",
                "independent",
                "paired",
                "gate publish",
                "--submit",
            ):
                self.assertIn(requirement, guide.lower())
        campaign = self.read("skills/oss-maintenance/SKILL.md")
        for guide in (individual, campaign):
            for requirement in (
                "has_pull_requests",
                "pull_request_creation_policy",
                "patch digest",
                "median paired",
                "regression",
                "merged",
            ):
                self.assertIn(requirement, guide.lower())
        self.assertIn("{{performance_table}}", campaign)
        self.assertIn("--input FIXTURE", campaign)
        self.assertIn("oss-maintenance", self.read("skills/hci-paper-writing/SKILL.md"))

    def test_ai_pr_policy_requirement_reaches_each_entry_point(self):
        rule = (
            "Open AI-generated pull requests only in repositories whose current policy allows "
            "AI-generated pull requests."
        )
        for path in (
            "rules/AGENTS.md",
            "skills/operating-rules/SKILL.md",
            "skills/operating-rules/references/upstream-prs.md",
            "skills/oss-maintenance/SKILL.md",
        ):
            with self.subTest(path=path):
                guide = self.read(path)
                self.assertIn(rule, guide)
                lowered = guide.lower()
                self.assertIn("prohibit", lowered)
                self.assertIn("agent guidance to maintainers", lowered)
                self.assertIn("permission for ai-generated pull requests", lowered)
        for path in (
            "skills/operating-rules/references/upstream-prs.md",
            "skills/oss-maintenance/SKILL.md",
        ):
            with self.subTest(policy_files=path):
                guide = self.read(path)
                for filename in (
                    "CONTRIBUTING.md",
                    "AGENTS.md",
                    "CLAUDE.md",
                    ".github/copilot-instructions.md",
                ):
                    self.assertIn(filename, guide)
