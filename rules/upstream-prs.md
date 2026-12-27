---
trigger: model_decision
description: "Apply to upstream bug reports, fixes, performance changes, features, submission and follow-up."
---

# Upstream contributions

Use `oss-maintenance` for every coordinated campaign, including a single candidate or a follow-up to one. Keep the work local if the skill or trusted coordinator is unavailable. The coordinator uses OSS Sweep `gate issue` and `gate publish` to preview reports and PRs. Only the coordinator may add `--submit` within verified authorization. A local reservation or daily count cannot authorize a submission.

## Independent checks

Start a fresh reviewer session for each check. Withhold chat history, implementation notes, earlier verdicts and test outcomes. Have the reviewer assess the expected behavior and exact diff before comparing findings. For campaign PRs, use a stateless, blinded `gate audit` on the trusted coordinator. Each new attempt supersedes the earlier approval even if interrupted. Require the latest unedited approval from that coordinator. Manual reviews support local drafts only.

For campaign tests, use `oss_sweep.clean_run` with the same commits, recipe and fixtures on separate disposable Linux and Windows hosts. Remove credentials, chat history and network access. Verify each host and its logs before embedding the complete `clean_receipt` in the matching platform entry of `evidence.runs`. Never run untrusted code on the coordinator.

## Agent-discovered bugs

Start with an issue. Handle sensitive evidence and suspected vulnerabilities privately. Check repository and owner policies for AI use, reporting, disclosure and authorship. Search open and closed issues, comments, commits and PRs. Reuse an existing report and credit its author. Hold duplicates and declined work without further contact.

For a new report, independently reproduce the failure on a pinned revision. Draft one issue with the observed and expected behavior, user impact and minimal steps. Include `An AI agent found this bug.` in the report and the linked PR. Follow the project template. Obtain human approval and separate permission to file before submitting. Stay local if the project declines agent reports or the evidence is uncertain.

Wait for an independent maintainer to request a fix on the open report. Only a verified prior `sweep-auto-fixes` grant for the coordinator's unchanged report can authorize a follow-up bugfix without a reply. Apply all checks in `oss-maintenance`. A self-filed issue alone establishes no user demand. Respect objections and silence without reminders.

## Individual contributions

1. **Verify demand and consent.** Link the upstream issue or maintainer request and state who is affected. Check that the project welcomes this specific contribution under its current policy. Verify any assignment or required invitation. Confirm the operator's authorization covers the target and proposed action. Keep unsolicited findings local when demand, consent or authorization is unclear.
2. **Check eligibility.** Read the repository's contribution, AI, disclosure and authorship rules across `CONTRIBUTING.md`, `AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`, `README.md`, and active policy issues or discussions. Read the defaults and profile in its owner's public `.github` repository. Open AI-generated pull requests only in repositories whose current policy allows AI-generated pull requests. Keep AI-generated changes local when a repository or owner prohibits AI-generated pull requests, restricts agent guidance to maintainers, or omits permission for AI-generated pull requests. Check `has_pull_requests` and `pull_request_creation_policy` on `GET /repos/{owner}/{repo}`. Stop if pull requests are disabled. For `collaborators_only`, verify `permissions.push` with the publishing account. Search open and relevant closed issues, comments, commits and PRs. A fix in a comment counts as existing work.
3. **Resolve design before coding.** Treat changes to public API, arguments, defaults, output or dependencies and choices between plausible behaviors as design decisions. Require agreement on that design in the issue from an `OWNER`, `MEMBER` or `COLLABORATOR`. Check the comment and author association with `gh api repos/OWNER/REPO/issues/comments/ID`. Link the agreement in the PR. Leave unresolved design proposals to the operator.
4. **Verify independently.** Reproduce the problem on a pinned current base. Make a focused patch in an isolated checkout. Have a separate reviewer check the exact base, head and patch digest, rerun the comparison and inspect the results. Record commands, environments, inputs, exit statuses and artifacts. For a defect, show the expected failure and passing fix. For performance work, require passing correctness checks on both revisions. Compare paired runs of the same workload and input hash using fixed units, a minimum gain and a regression limit chosen in advance. Report the median paired change, variation, tradeoffs and end-to-end impact. Recheck after each revision or rebase.
5. **Publish within scope.** Confirm the target third-party repository and diff before pushing. Reread comments, check policy and consent again, and stop on objections or overlapping work. Use the upstream template, disclose assistance as required and include the actual results and limitations. Verify live CI. Record missing checks explicitly.
6. **Check after merge.** Inspect the merged diff and CI, then verify the affected behavior at the merged revision. Record the commit, the result and any pending release or downstream verification. Label unavailable checks as unverified. Keep follow-up work within the original authorization.

Merge a branch of your own repository with a merge commit when an upstream issue or pull request links one of its commits. A squash or rebase merge rewrites that commit, and the linked commit then remains only in GitHub's pull request refs, which a clone does not fetch.
