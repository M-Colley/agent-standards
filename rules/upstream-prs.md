---
trigger: model_decision
description: "Apply whenever encountering an actionable upstream defect or preparing contributions across upstream repositories."
---

# Prepare Pull Requests for Actionable Upstream Issues

Use the `oss-maintenance` skill for coordinated upstream contribution campaigns. For a standalone upstream defect, follow these steps.

1. Read the contribution policy. Check open and relevant closed issues and pull requests for duplicates. Confirm the defect on the latest upstream branch.
2. Use a clean checkout. Follow upstream conventions and keep the patch focused. Record the reproduction result and show that the same check passes with the fix.
3. Confirm the target third-party repository and diff summary before pushing or submitting. Apply any existing authorization to its recorded scope. Include reproduction steps and observed test results in readable prose. Check upstream CI after submission.
