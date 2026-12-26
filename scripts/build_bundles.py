#!/usr/bin/env python3
"""Generate the rules skill for chat apps and build the Claude and ChatGPT upload ZIP files."""

from __future__ import annotations

import argparse
import sys
import textwrap
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RULES_SKILL = "operating-rules"
RULES_SKILL_DESCRIPTION = (
    "Global operating rules from agent-standards for tone, technical prose, open science, "
    "engineering and dependencies, Git hygiene, CI verification, upstream pull requests, and "
    "model routing. Load at the start of every writing, coding, review, Git, or pull request "
    "task whenever these Global Operating Rules are not already part of your instructions."
)
UPSTREAM_POINTER = (
    "Read [references/upstream-prs.md](references/upstream-prs.md) before proposing, publishing or "
    "following up on an upstream change, including a performance improvement."
)
PLUGIN_ARCHIVE = "agent-standards-plugin.zip"
# Files the Claude app, Cowork, and ChatGPT load from the plugin; hooks need rules/ and scripts.
PLUGIN_PATHS = (
    ".claude-plugin/plugin.json",
    ".codex-plugin/plugin.json",
    "LICENSE",
    "README.md",
    "assets",
    "rules",
    "scripts/claude_session_start.py",
    "scripts/stop_prose_gate.py",
    "skills",
)
SKIP_NAMES = {"__pycache__", ".DS_Store", "Thumbs.db"}
ZIP_EPOCH = (1980, 1, 1, 0, 0, 0)


def strip_frontmatter(text: str) -> str:
    """Drop a leading YAML frontmatter block, such as the Antigravity rule trigger."""
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[end + 5 :]
    return text


def rules_skill_files(root: Path = REPO_ROOT) -> dict[str, str]:
    """Render the generated rules skill files, keyed by path relative to the skill folder."""
    core = (root / "rules" / "AGENTS.md").read_text(encoding="utf-8").strip()
    upstream = strip_frontmatter((root / "rules" / "upstream-prs.md").read_text(encoding="utf-8"))
    description = textwrap.indent(textwrap.fill(RULES_SKILL_DESCRIPTION, width=78), "  ")
    skill_md = (
        f"---\nname: {RULES_SKILL}\ndescription: >-\n{description}\n---\n\n"
        f"{core}\n\n{UPSTREAM_POINTER}\n"
    )
    return {"SKILL.md": skill_md, "references/upstream-prs.md": upstream.strip() + "\n"}


def stale_rules_skill(root: Path = REPO_ROOT) -> list[str]:
    """List generated rules skill files that differ from their source in rules/."""
    skill_dir = root / "skills" / RULES_SKILL
    stale = []
    for rel, expected in rules_skill_files(root).items():
        path = skill_dir / rel
        if not path.is_file() or path.read_text(encoding="utf-8") != expected:
            stale.append(f"skills/{RULES_SKILL}/{rel}")
    return stale


def sync_rules_skill(root: Path = REPO_ROOT) -> list[str]:
    """Rewrite the stale generated rules skill files and return their paths."""
    stale = stale_rules_skill(root)
    for rel, text in rules_skill_files(root).items():
        path = root / "skills" / RULES_SKILL / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    return stale


def collect(base: Path, rel: str) -> dict[str, Path]:
    """Map archive names to files under base/rel, skipping caches and OS metadata."""
    path = base / rel
    files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
    return {
        f.relative_to(base).as_posix(): f
        for f in files
        if not SKIP_NAMES.intersection(f.relative_to(base).parts)
    }


def write_zip(target: Path, entries: dict[str, Path]) -> None:
    """Write a reproducible ZIP with sorted entries, a fixed timestamp, and fixed permissions."""
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name, date_time=ZIP_EPOCH)
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, entries[name].read_bytes())


def build(out_dir: Path, root: Path = REPO_ROOT) -> list[Path]:
    """Write the plugin ZIP and one ZIP per skill, each skill inside its own top-level folder."""
    stale = stale_rules_skill(root)
    if stale:
        raise ValueError(f"Run `python scripts/build_bundles.py sync` to update: {stale}")
    out_dir.mkdir(parents=True, exist_ok=True)
    plugin_entries: dict[str, Path] = {}
    for rel in PLUGIN_PATHS:
        plugin_entries.update(collect(root, rel))
    built = [out_dir / PLUGIN_ARCHIVE]
    write_zip(built[0], plugin_entries)
    skills_root = root / "skills"
    for skill_dir in sorted(p for p in skills_root.iterdir() if (p / "SKILL.md").is_file()):
        target = out_dir / f"{skill_dir.name}.zip"
        write_zip(target, collect(skills_root, skill_dir.name))
        built.append(target)
    return built


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("sync", help=f"Regenerate skills/{RULES_SKILL} from rules/.")
    commands.add_parser("check", help=f"Fail when skills/{RULES_SKILL} differs from rules/.")
    build_parser = commands.add_parser("build", help="Write the plugin and skill ZIP files.")
    build_parser.add_argument("--out", type=Path, default=REPO_ROOT / "dist")
    args = parser.parse_args(argv)

    if args.command == "sync":
        for path in sync_rules_skill():
            print(f"updated {path}")
        return 0
    if args.command == "check":
        stale = stale_rules_skill()
        for path in stale:
            print(f"stale: {path} (run `python scripts/build_bundles.py sync`)", file=sys.stderr)
        return 1 if stale else 0
    try:
        built = build(args.out)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    for path in built:
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
