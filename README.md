# HCI and Open Science Agent Standards

[![Validate Agent Standards](https://github.com/M-Colley/agent-standards/actions/workflows/validate.yml/badge.svg)](https://github.com/M-Colley/agent-standards/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Default-on operating rules, HCI empirical manuscript skill, four-gate peer-review rubric, automated LaTeX prose gates, and companion engineering skills ([`mattpocock/skills`](https://github.com/mattpocock/skills)) for Google Antigravity, Claude Code, OpenAI Codex, the Claude app, and ChatGPT.

## Default-On Architecture

Every target installation activates universal engineering and prose rules and loads manuscript, maintenance, and software engineering skills on demand.

| Agent Surface | Always-On Global Rules | On-Demand Skills | Companion Engineering Skills ([`mattpocock/skills`](https://github.com/mattpocock/skills)) | Mechanical `Stop` Gate |
| :--- | :--- | :--- | :--- | :--- |
| **Antigravity** (App, CLI, IDE) | `~/.gemini/config/plugins/agent-standards/rules/AGENTS.md` + `upstream-prs.md` | `~/.gemini/config/plugins/agent-standards/skills/` (auto or `/<skill>`) | `~/.gemini/config/plugins/mattpocock-skills/skills/*` (27 promoted skills, auto or `/<skill>`) | `hooks.json` (`stop_prose_gate.py`) |
| **Claude Code** (CLI, VS Code, JetBrains, Desktop) | `~/.claude/CLAUDE.md` (or plugin `SessionStart` + `SubagentStart` hooks) | `~/.claude/skills/` (auto or `/<skill>`) | `~/.claude/skills/*` via `install.py`, or `mattpocock-skills@claude-plugins-official` (auto-deduplicated) | `~/.claude/settings.json` `hooks.Stop` (or plugin `Stop` hook) |
| **OpenAI Codex** (CLI and Desktop App) | `~/.codex/AGENTS.md` (or `$CODEX_HOME/AGENTS.md`) | `~/.codex/skills/` (auto or `$<skill>`) | `~/.codex/skills/*` via `install.py`, or `mattpocock-skills@mattpocock` (auto-deduplicated) | Run `python -m mechcheck check .` via `AGENTS.md` + `SKILL.md` |
| **Claude app** (Web, Desktop, Mobile, Cowork) | `operating-rules` skill (Cowork also loads the plugin hooks) | Plugin skills (auto, `/`, or **+ > Plugins**) | `mattpocock/skills` added as a second marketplace | Cowork: plugin `Stop` hook; chat: run `mechcheck` via `SKILL.md` |
| **ChatGPT** (Web, Desktop, Mobile) | `operating-rules` skill | Plugin or uploaded skills (auto or `@`) | `mattpocock/skills` imported as a second marketplace | Run `python -m mechcheck check .` via `SKILL.md` |

## Quickstart: Enable Everywhere by Default

Clone the repository once and run the zero-dependency Python 3.12+ installer to configure Antigravity, Claude Code, and Codex with all rules, skills, companion [`mattpocock/skills`](https://github.com/mattpocock/skills) workflows, and hooks enabled by default across every workspace on your machine:

```bash
git clone https://github.com/M-Colley/agent-standards ~/.gemini/config/plugins/agent-standards
python ~/.gemini/config/plugins/agent-standards/scripts/install.py
```

New sessions in Antigravity, Claude Code, and Codex load the global operating rules and offer `hci-paper-writing`, `oss-maintenance`, and the promoted engineering skills. [Matt Pocock Skills](https://github.com/mattpocock/skills)

The Claude app and ChatGPT install the plugin from this repository's marketplace or from the ZIP files of the [latest release](https://github.com/M-Colley/agent-standards/releases/latest). Sections 4 and 5 below give the steps.

## Open Source Maintenance Campaigns

Invoke `/oss-maintenance` in Antigravity or Claude Code and `$oss-maintenance` in Codex. Agent-discovered bugs start with an issue. Reuse an existing report or verify consent and reproduce the failure before filing one. New reports and linked PRs disclose `An AI agent found this bug.` The maintainer can request a fix on the issue or explicitly authorize follow-up bugfixes in advance with `sweep-auto-fixes`. Keep sensitive findings private.

One trusted coordinator checks consent, policy, human authorization and independent evidence. Open AI-generated pull requests only in repositories whose current policy allows AI-generated pull requests. Before a PR, `gate audit` requests a fresh review without prior chat, verdicts or test results. Disposable Linux and Windows hosts rerun the tests with `oss_sweep.clean_run`. The coordinator verifies the latest approval and both receipts. Keep untrusted code execution off the coordinator.

OSS Sweep `gate issue` and `gate publish` preview each submission. Only `--submit` requests publication. The default limits per repository are one new report and three new PRs per UTC day, with at most three open PRs at a time. Honor lower upstream limits. Keep work local if the coordinator cannot verify eligibility. Verify the merged behavior and record any remaining work. [Open Source Maintenance skill](skills/oss-maintenance/SKILL.md)

## Detailed Setup and Usage by Agent

### 1. Google Antigravity (App, CLI, and IDE)

Clone `agent-standards` and run `scripts/install.py` targeting Antigravity to install both `agent-standards` and `mattpocock-skills` globally:

```bash
git clone https://github.com/M-Colley/agent-standards ~/.gemini/config/plugins/agent-standards
python ~/.gemini/config/plugins/agent-standards/scripts/install.py --agents antigravity
```

If you install `agent-standards` via `agy plugin install https://github.com/M-Colley/agent-standards`, still run `python ~/.gemini/config/plugins/agent-standards/scripts/install.py --agents antigravity` once so the flat `mattpocock-skills` plugin bundle is staged under `~/.gemini/config/plugins/mattpocock-skills`.

* **Default-on behavior**: Antigravity loads both `agent-standards` and `mattpocock-skills` automatically on the next turn with `"disabled": false`. Therefore, `rules/AGENTS.md` applies on every turn, `rules/upstream-prs.md` activates whenever upstream dependency bugs appear, `hooks.json` runs `scripts/stop_prose_gate.py` automatically whenever `.tex` files change, `hci-paper-writing` activates automatically whenever you draft, edit, or review academic prose, and all 27 promoted engineering and productivity skills from `mattpocock/skills` are available on demand.
* **Explicit invocation and UI controls**: Type `/hci-paper-writing`, `/grill-me`, `/grill-with-docs`, `/tdd`, `/to-spec`, `/to-tickets`, or `/setup-matt-pocock-skills` in chat to invoke skills explicitly, or open **Customizations > Installed** in the Antigravity App to inspect **HCI and Open Science Standards** and **Matt Pocock Skills**.

### 2. Claude Code (CLI, IDE Extensions, and Desktop)

Two installation methods keep all rules, skills, companion `mattpocock/skills` workflows, and hooks enabled by default in Claude Code.

#### Method A: Global Configuration Sync (Recommended for CLI + VS Code + JetBrains + Desktop + `-p` Headless Runs)

Run the installer targeting Claude Code (honors `CLAUDE_CONFIG_DIR`, defaulting to `~/.claude`):

```bash
python scripts/install.py --agents claude
```

* **Default-on behavior**: Writes the managed rules block into `~/.claude/CLAUDE.md` (preserving any personal instructions outside `<!-- BEGIN AGENT-STANDARDS -->`), installs `~/.claude/skills/hci-paper-writing/` plus all 27 promoted skills from `mattpocock/skills` (unless `mattpocock-skills` is already enabled in `~/.claude/settings.json`), and registers `~/.claude/hooks/agent-standards-stop.py` under `hooks.Stop` in `~/.claude/settings.json`. Consequently, every interactive chat, IDE panel, subagent, and non-interactive `claude -p` run inherits the rules, skills, and LaTeX `Stop` gate automatically.
* **Explicit invocation**: Claude activates model-invoked skills automatically from frontmatter descriptions; type `/hci-paper-writing`, `/grill-me`, `/grill-with-docs`, `/tdd`, or `/setup-matt-pocock-skills` in chat whenever you want to invoke a skill manually.

#### Method B: Native Claude Code Marketplace Plugins

Install both plugins directly via the Claude Code CLI so Claude Code manages updates automatically:

```bash
claude plugin marketplace add M-Colley/agent-standards
claude plugin install agent-standards@agent-standards
claude plugin install mattpocock-skills@claude-plugins-official
```

Inside an active Claude Code interactive session, run the equivalent slash commands:

```text
/plugin marketplace add M-Colley/agent-standards
/plugin install agent-standards@agent-standards
/plugin install mattpocock-skills@claude-plugins-official
```

* **Default-on behavior**: `.claude-plugin/plugin.json` wires `SessionStart` and `SubagentStart` (`scripts/claude_session_start.py`) to inject `rules/AGENTS.md` into every main thread and subagent automatically, wires `Stop` (`scripts/stop_prose_gate.py`) to block turn completion when modified `.tex` files violate prose or `mechcheck` rules, and registers `/hci-paper-writing` alongside `mattpocock-skills`. If Method A is also run on the same machine, `install.py` detects enabled plugins in `~/.claude/settings.json` and skips duplicate hooks and flat skill copies automatically.

### 3. OpenAI Codex (CLI and Desktop App)

Sync the global Codex rules and skill directories (honors `CODEX_HOME`, defaulting to `~/.codex`):

```bash
python scripts/install.py --agents codex
```

Alternatively, if you prefer Codex's native marketplace updater for `mattpocock/skills`, register the marketplace and plugin via the Codex CLI before or after running `install.py`:

```bash
codex plugin marketplace add mattpocock/skills
codex plugin add mattpocock-skills@mattpocock
```

* **Default-on behavior**: Codex loads `~/.codex/AGENTS.md` unconditionally at the start of every Codex CLI and Codex Desktop App conversation, including delegated subagents and review agents, across all repositories. Additionally, `install.py` installs `hci-paper-writing` plus all 27 promoted `mattpocock/skills` directories (each including `agents/openai.yaml`) into `~/.codex/skills/`, automatically skipping flat `mattpocock/skills` copies whenever `mattpocock-skills@mattpocock` is already enabled in `~/.codex/config.toml`.
* **Explicit invocation**: Codex prefixes skills with `$`. Type `$hci-paper-writing`, `$grill-me`, `$grill-with-docs`, `$tdd`, or `$setup-matt-pocock-skills` in any Codex CLI or Desktop prompt to invoke a skill explicitly.

### 4. Claude App (Web, Desktop, Mobile, and Cowork)

Add this repository as a plugin marketplace in the Claude app. Open **Plugins** in the sidebar (**Customize > Plugins** in some organizations), select **Add > Add marketplace**, and enter `https://github.com/M-Colley/agent-standards`. Then install **HCI and Open Science Standards** from that marketplace. The plugin applies to chats on the web, in the desktop app, and in the mobile apps, and to Cowork tasks. [Claude plugins](https://claude.com/docs/plugins/overview)

Users without marketplace access download `agent-standards-plugin.zip` from the [latest release](https://github.com/M-Colley/agent-standards/releases/latest) and select **Add > Upload plugin**. Organization sync from GitHub requires a private or internal repository. Team and Enterprise owners therefore upload the same ZIP in the organization's plugin settings and set its availability for members.

* **Default-on behavior**: Chat loads plugin skills and ignores plugin hooks. The `operating-rules` skill therefore carries `rules/AGENTS.md` and `rules/upstream-prs.md` into chat, and its description directs Claude to load it at the start of writing, coding, review, Git, and pull request tasks. Cowork also loads the plugin hooks, which call `python` on the `PATH`.
* **Explicit invocation**: Type `/` or select **+ > Plugins** in a chat to pick `operating-rules`, `hci-paper-writing`, or `oss-maintenance`. Add `https://github.com/mattpocock/skills` as a second marketplace for the companion engineering skills.

### 5. ChatGPT (Web, Desktop, and Mobile)

ChatGPT reads `.agents/plugins/marketplace.json` and the same skill folders as Codex. The install path depends on the account type. [Plugins in ChatGPT](https://help.openai.com/en/articles/20001256), [Skills in ChatGPT](https://help.openai.com/en/articles/20001066)

* **Workspace admins**: Open **Plugins > Add > Import marketplace** in the workspace admin console, enter `https://github.com/M-Colley/agent-standards` as the source, and leave the path empty. ChatGPT then syncs the marketplace daily. Admins can also select **Add > Upload plugin** with `agent-standards-plugin.zip` from the latest release. Set the installation policy for members afterwards. Import `https://github.com/mattpocock/skills` the same way for the companion engineering skills.
* **Individual skills**: Eligible Business, Enterprise, Healthcare, and Edu accounts select **Plugins** in the sidebar, open the **Skills** tab, and select **Add > Upload from your computer**. Upload `operating-rules.zip`, `hci-paper-writing.zip`, and `oss-maintenance.zip` from the latest release. Personal skills do not sync between the desktop app and the web or mobile apps, so upload them on each surface.
* **ChatGPT desktop app**: Register the marketplace with the Codex CLI and restart the ChatGPT desktop app. Then open the **Plugins** directory in Work mode or Codex, choose the `agent-standards` marketplace, and install the plugin. `codex plugin add agent-standards@agent-standards` installs the same plugin in the Codex CLI.

```bash
codex plugin marketplace add M-Colley/agent-standards
```

* **Default-on behavior**: ChatGPT selects the three skills from their descriptions and runs no plugin hooks. Mention a skill with `@` to invoke it explicitly. The `Stop` gate does not run in ChatGPT, so run `mechcheck` as `hci-paper-writing` instructs.

### 6. Gemini CLI (Optional Companion Surface)

When also using the standalone Gemini CLI, install the two promoted buckets from [`mattpocock/skills`](https://github.com/mattpocock/skills) directly:

```bash
gemini skills install https://github.com/mattpocock/skills.git --path skills/engineering
gemini skills install https://github.com/mattpocock/skills.git --path skills/productivity
```

## Included and Companion Components

* `rules/AGENTS.md` and `rules/upstream-prs.md`: Always-on and conditional rules enforcing concise candid tone, HCI technical register, single-line prose paragraph reflow with formatter-safe code/commit limits, prose dash prohibition with lexical hyphen retention, banned rhetorical styles, open science, codebase ownership, permissive dependency reuse, newest stable software and runtime version targeting, auto-fixers, live CI verification (`gh pr checks` and `gh run view --log-failed`), merged-branch cleanup, upstream pull requests with maintainer design agreement for feature PRs, and model tiering.
* `skills/hci-paper-writing/`: Progressive-disclosure skill (`SKILL.md`, `references/colley-hci-spec.md`, `references/peer-review-rubric.md`, and `agents/openai.yaml`) encoding the Colley et al. (CHI, IMWUT, AutomotiveUI) quantitative style specification, mixed-effects and equivalence-testing (`TOST` / $BF_{01}$) statistical reporting rules, a four-gate peer-review rubric, and [`mechcheck`](https://github.com/M-Colley/mechcheck) verification.
* `skills/oss-maintenance/` defines candidate selection, maintainer design agreement for design changes, independent patch verification, before-and-after evidence, worker recovery, publication rules, and revision and CI follow-up for upstream contribution campaigns.
* [`mattpocock/skills`](https://github.com/mattpocock/skills) (`mattpocock-skills`, automatically cloned and synced by `scripts/install.py`): Promoted engineering skills (`ask-matt`, `code-review`, `codebase-design`, `diagnosing-bugs`, `domain-modeling`, `grill-with-docs`, `implement`, `implement-spec`, `improve-codebase-architecture`, `pr`, `prototype`, `research`, `retro`, `setup-matt-pocock-skills`, `tdd`, `to-spec`, `to-tickets`, `triage`, `wayfinder`, `wizard`) and productivity skills (`grill-me`, `grilling`, `handoff`, `teach`, `to-questionnaire`, `wait-what`, `writing-for-agents`). Run `/setup-matt-pocock-skills` (or `$setup-matt-pocock-skills` in Codex) once per repository when configuring issue-tracker and documentation conventions for that workflow.
* `skills/operating-rules/`: Generated copy of `rules/AGENTS.md` and `rules/upstream-prs.md` for the Claude app and ChatGPT, which ignore plugin hooks and global rule files. On the other surfaces, its description lets the agent skip it while the global rules are loaded.
* `hooks.json`, `scripts/stop_prose_gate.py`, and `scripts/claude_session_start.py`: Cross-platform Python 3.12+ lifecycle hooks for Antigravity and Claude Code.
* `.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`, and `scripts/build_bundles.py`: Marketplace manifests for Claude and for ChatGPT and Codex, and the builder of the reproducible upload ZIPs (`agent-standards-plugin.zip` and one ZIP per skill).

## Updating, Verification, and Removal

### Opt-in updates on use

Enable automatic updates after installing the managed files. Select the hosts that you installed through `install.py`. To enroll an older installation, pass `--baseline /path/to/trusted/prior-checkout` with the source that matches its managed content.

```sh
python -I scripts/auto_update.py enable --agents claude codex
```

The updater checks at most once every 24 hours per installation. The interval also applies after a failed check. It verifies a successful validation run for the current upstream `main` commit and verifies the downloaded files against that revision. It applies the managed rules block and first-party skill text and metadata. Locally edited managed files or existing unmanaged skill directories stop the update before it changes files. Use the regular installer or the appropriate marketplace updater for executable hooks, plugin manifests, and companion skills.

The installer registers an executable-form Claude Code `SessionStart` hook when you enroll Claude. Enable the hook in Claude's settings if your installation requires confirmation. Rules and skill catalogs loaded before the hook may require another session. The wrapper below checks before launching the host. [Claude Code hook reference](https://code.claude.com/docs/en/hooks#exec-form-and-shell-form)

```sh
python -I "$HOME/.cache/agent-standards/auto-update/auto_update.py" run -- codex
```

```powershell
python -I "$HOME/.cache/agent-standards/auto-update/auto_update.py" run -- codex
```

Pass the actual CLI executable if your command is a shell alias or shim. For graphical clients launched through their own shortcuts, use the installed runner's `check` action in your sign-in task or scheduler. Codex and Antigravity may load the files when their next session starts. To enroll an Antigravity copy installed outside a Git checkout, include `antigravity` in `--agents`. Keep the manual Git update workflow for a plugin installed as a checkout.

```sh
python -I "$HOME/.cache/agent-standards/auto-update/auto_update.py" check
python -I "$HOME/.cache/agent-standards/auto-update/auto_update.py" refresh
python -I "$HOME/.cache/agent-standards/auto-update/auto_update.py" disable
```

`refresh` bypasses the daily interval. Use `--offline` with `check`, `refresh`, or `run` for one invocation. Set `AGENT_STANDARDS_OFFLINE=1` in the host's environment for an offline session. `disable` removes the startup hook and turns off checks. Installed rules and skills remain available for offline use.

### Shared section in the AGENTS.md of each repository

`templates/agents-defects.md` tells agents to report and fix the defects that they encounter, including defects in upstream packages. `scripts/sync_repo_rules.py` adds this section to `AGENTS.md` in every repository of an owner through one pull request per repository. The script needs an authenticated GitHub CLI. It lists the changes and submits them only with `--submit`. To change the text everywhere, edit the template and run the script again.

```bash
python scripts/sync_repo_rules.py --owner M-Colley --exclude "*-archive"
```

### Rules skill and release ZIPs

Edit the rules only in `rules/`, then regenerate `skills/operating-rules/`. `validate_repo.py` fails while the generated copy differs from its source. Build the upload ZIPs locally to test them before a release:

```bash
python scripts/build_bundles.py sync
python scripts/build_bundles.py build --out dist
```

Publishing a GitHub release runs `.github/workflows/release.yml`, which attaches the ZIP files to that release. Raise the version in `pyproject.toml` and the three `plugin.json` manifests before each release.

### Manual update and removal

Pull upstream `agent-standards` changes and re-sync all installed agents (which also fast-forwards the cached [`mattpocock/skills`](https://github.com/mattpocock/skills) repository and updates all installed skill targets):

```bash
git -C ~/.gemini/config/plugins/agent-standards pull
python ~/.gemini/config/plugins/agent-standards/scripts/install.py
```

Verify zero drift across installed targets or run the full repository test suite:

```bash
python scripts/install.py --check
python scripts/validate_repo.py
python -m unittest discover -s scripts -p "test_*.py"
```

Remove all managed blocks, skills (including managed `mattpocock/skills` installations), hooks, and plugin files cleanly while preserving unrelated user settings:

```bash
python scripts/install.py --uninstall
```
