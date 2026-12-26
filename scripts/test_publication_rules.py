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
        commands = re.findall(r"`python -m oss_sweep gate ([^`]+)`", skill)
        parsed = [shlex.split(cmd) for cmd in commands]
        self.assertEqual(
            [cmd[0] for cmd in parsed], ["authorize", "prepare", "publish", "pause", "reconcile"]
        )
        self.assertEqual(
            parsed[0][1:], ["URL", "--consent", "COMMENT_URL", "--limit", "1", "--max-open", "1"]
        )
        patch = ["TASK", "--checkout", "CHECKOUT", "--head", "HEAD_SHA"]
        self.assertEqual(parsed[1][1:], patch)
        self.assertEqual(
            parsed[2][1:],
            [*patch, "--review", "REVIEW", "--evidence", "EVIDENCE", "--plan", "PLAN"],
        )
        self.assertLess(skill.index(commands[2]), skill.index("`--submit`"))
        self.assertIn("`gate reserve` and `pr-limit` are advisory", skill)
        self.assertIn("OSS Sweep consent v1", skill)
        self.assertIn("verification_sha256", skill)
        self.assertIn("separate demand URL", skill)
        self.assertIn("Post-merge checks", skill)
        self.assertNotIn("Have workers push", skill)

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
