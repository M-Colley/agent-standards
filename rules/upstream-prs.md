---
trigger: model_decision
description: "Apply whenever encountering an actionable upstream defect or preparing contributions across upstream repositories."
---

# Prepare Pull Requests for Actionable Upstream Issues

Use the `oss-maintenance` skill for coordinated upstream contribution campaigns. For a standalone upstream defect, follow these steps.

1. Read the contribution policy of the repository and the defaults and profile in its owner's public `.github` repository. Read `has_pull_requests` and `pull_request_creation_policy` from `GET /repos/{owner}/{repo}`. Stop when pull requests are turned off. For `collaborators_only`, confirm that the same request made with the publishing account's token returns `permissions.push` as `true`. Check open and relevant closed issues, their comments, and pull requests for duplicates. Confirm the defect on the latest upstream branch. Treat a change that adds or changes public API, arguments, defaults, output or dependencies, or that picks one of several plausible behaviors the issue leaves open, as a design change. Open its PR only after a maintainer with the author association `OWNER`, `MEMBER` or `COLLABORATOR` has agreed on that design in the issue. Check that association with `gh api repos/OWNER/REPO/issues/comments/ID --jq .author_association` or with `python -m oss_sweep pr-design`. Without that agreement, write no code and leave any design proposal to the operator.
2. Use a clean checkout. Follow upstream conventions and keep the patch focused. Record the reproduction result and show that the same check passes with the fix.
3. Confirm the target third-party repository and diff summary before pushing or submitting. Reread the issue's comments immediately before posting. Apply any existing authorization to its recorded scope. Include reproduction steps and observed test results in readable prose. Link the maintainer's agreement for a design change. Check upstream CI after submission. When the pull request shows no checks, for example while workflows from a first-time contributor await maintainer approval, report that no checks ran.

Merge a branch of your own repository with a merge commit when an upstream issue or pull request links one of its commits. A squash or rebase merge rewrites that commit, and the linked commit then remains only in GitHub's pull request refs, which a clone does not fetch.

Keep suspected security vulnerabilities out of public issues, pull requests, and comments. Draft a private report for the operator.
