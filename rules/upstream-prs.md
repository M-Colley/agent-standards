---
trigger: model_decision
description: "Apply to upstream fixes, performance changes, features, submission and follow-up."
---

# Upstream contributions

Use `oss-maintenance` for every coordinated campaign, including a single candidate or a follow-up to one. Keep the work local if the skill or trusted coordinator is unavailable. The coordinator uses OSS Sweep `gate publish` to preview a campaign PR. Only the coordinator may add `--submit` within verified authorization. A local reservation or daily count cannot authorize a submission.

## Individual contributions

1. **Verify demand and consent.** Link the upstream issue or maintainer request and state who is affected. Check that the project welcomes this specific contribution under its current policy. Verify any assignment or required invitation. Confirm the operator's authorization covers the target and proposed action. Keep unsolicited findings local when demand, consent or authorization is unclear.
2. **Check eligibility.** Read the repository's contribution, AI, disclosure and authorship rules. Read the defaults and profile in its owner's public `.github` repository. Check `has_pull_requests` and `pull_request_creation_policy` on `GET /repos/{owner}/{repo}`. Stop if pull requests are disabled. For `collaborators_only`, verify `permissions.push` with the publishing account. Search open and relevant closed issues, comments, commits and PRs. A fix in a comment counts as existing work.
3. **Resolve design before coding.** Treat changes to public API, arguments, defaults, output or dependencies and choices between plausible behaviors as design decisions. Require agreement on that design in the issue from an `OWNER`, `MEMBER` or `COLLABORATOR`. Check the comment and author association with `gh api repos/OWNER/REPO/issues/comments/ID`. Link the agreement in the PR. Leave unresolved design proposals to the operator.
4. **Verify independently.** Reproduce the problem on a pinned current base. Make a focused patch in an isolated checkout. Have a separate reviewer check the exact base, head and patch digest, rerun the comparison and inspect the results. Record commands, environments, inputs, exit statuses and artifacts. For a defect, show the expected failure and passing fix. For performance work, require passing correctness checks on both revisions. Compare paired runs of the same workload and input hash using fixed units, a minimum gain and a regression limit chosen in advance. Report the median paired change, variation, tradeoffs and end-to-end impact. Recheck after each revision or rebase.
5. **Publish within scope.** Confirm the target third-party repository and diff before pushing. Reread comments, check policy and consent again, and stop on objections or overlapping work. Use the upstream template, disclose assistance as required and include the actual results and limitations. Verify live CI. Record missing checks explicitly.
6. **Check after merge.** Inspect the merged diff and CI, then verify the affected behavior at the merged revision. Record the commit, the result and any pending release or downstream verification. Label unavailable checks as unverified. Keep follow-up work within the original authorization.

Merge a branch of your own repository with a merge commit when an upstream issue or pull request links one of its commits. A squash or rebase merge rewrites that commit, and the linked commit then remains only in GitHub's pull request refs, which a clone does not fetch.

Keep suspected security vulnerabilities out of public issues, pull requests, and comments. Draft a private report for the operator.
