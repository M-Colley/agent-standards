#!/usr/bin/env python3
"""Check for verified Agent Standards updates on explicitly configured hosts."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
from contextlib import closing, contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from install import (
    BEGIN_MARKER,
    END_MARKER,
    build_managed_block,
    resolve_cache_dir,
    resolve_claude_dir,
    resolve_codex_dir,
)

_ROOT = Path(__file__).resolve().parent.parent
_AGENTS = ("antigravity", "claude", "codex")
_CORE = "rules/AGENTS.md"
_UPSTREAM = "rules/upstream-prs.md"
_INTERVAL = 24 * 60 * 60
_SHA = re.compile(r"[0-9a-f]{40}")
_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_STATE = "settings.json"
_BOOTSTRAP = ("auto_update.py", "install.py", "verified_source.py")
_MAX_FILE = 2 * 1024 * 1024


def control_dir(home: Path) -> Path:
    return resolve_cache_dir(home) / "auto-update"


def _read(path):
    if path.resolve() != path:
        raise ValueError(f"Update paths must not be redirects: {path}")
    try:
        with path.open("rb") as handle:
            data = handle.read(_MAX_FILE + 1)
    except FileNotFoundError:
        return None
    if len(data) > _MAX_FILE:
        raise ValueError(f"File exceeds the managed update limit: {path}")
    return data


def _atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.resolve() != path:
        raise ValueError(f"Update paths must not be redirects: {path}")
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else None
    fd, temporary = tempfile.mkstemp(prefix=".agent-standards-", dir=path.parent)
    scratch = Path(temporary)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if mode is not None:
            scratch.chmod(mode)
        scratch.replace(path)
    finally:
        scratch.unlink(missing_ok=True)


def _load(path):
    data = _read(path)
    return json.loads(data) if data is not None else None


def _save(path, value):
    _atomic(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8"))


def _settings(path):
    value = _load(path)
    if value is not None and (
        not isinstance(value, dict)
        or not isinstance(value.get("targets"), dict)
        or not isinstance(value.get("inventory"), dict)
        or not isinstance(value.get("claude_hook"), dict)
    ):
        raise ValueError("Invalid managed update settings")
    return value


@contextmanager
def _lock(root):
    root.mkdir(parents=True, exist_ok=True)
    lock = root / "update.sqlite3"
    if lock.resolve() != lock:
        raise ValueError(f"Update lock must be a local file: {lock}")
    with closing(sqlite3.connect(lock, timeout=0)) as db:
        try:
            db.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise
            yield False
        else:
            try:
                yield True
            finally:
                db.rollback()


def _sources(root):
    paths = [root / _CORE, root / _UPSTREAM]
    skills = root / "skills"
    if not skills.is_dir():
        raise ValueError("Expected an Agent Standards source tree")
    for directory in sorted(skills.iterdir()):
        if not _SLUG.fullmatch(directory.name) or not (directory / "SKILL.md").is_file():
            continue
        paths.append(directory / "SKILL.md")
        paths.extend(sorted((directory / "references").rglob("*.md")))
        metadata = directory / "agents" / "openai.yaml"
        if metadata.is_file():
            paths.append(metadata)
    result = {}
    for path in paths:
        data = _read(path)
        if data is None:
            raise ValueError(f"Managed source file is missing: {path}")
        text = data.decode("utf-8")
        if "\0" in text:
            raise ValueError(f"Managed source file must be text: {path}")
        if path == root / _CORE and (BEGIN_MARKER in text or END_MARKER in text):
            raise ValueError("Canonical rules must omit the installer markers")
        # Fixed bytes across Git checkout line-ending settings.
        result[path.relative_to(root).as_posix()] = data.replace(b"\r\n", b"\n")
    return result


def _target(agent, root, name):
    if agent == "antigravity":
        return root / name, False
    if name == _CORE:
        return root / ("CLAUDE.md" if agent == "claude" else "AGENTS.md"), True
    if name.startswith("skills/"):
        return root / name, False
    return None, False


def _block(raw):
    begin = BEGIN_MARKER.encode()
    end = END_MARKER.encode()
    if raw is None or raw.count(begin) != 1 or raw.count(end) != 1:
        raise ValueError("Expected exactly one managed rules block")
    start = raw.index(begin)
    stop = raw.index(end) + len(end)
    if stop <= start:
        raise ValueError("Managed rules markers are out of order")
    return start, stop


def _digest(data):
    if data is None:
        return None
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def _plan(roots, previous, pending, sources):
    plan = {}
    names = sorted((previous.keys() | pending.keys() | sources.keys()) - {"block"})
    for agent, root in roots.items():
        if agent == "antigravity" and (Path(root) / ".git").exists():
            raise ValueError(
                "Use the manual Git update workflow for an Antigravity plugin checkout"
            )
        for name in names:
            target, managed_block = _target(agent, Path(root), name)
            if target is None:
                continue
            if name.startswith("skills/"):
                identifier = "/".join(name.split("/")[:2])
                if (
                    f"{identifier}/SKILL.md" not in previous
                    and f"{identifier}/SKILL.md" not in pending
                    and (Path(root) / identifier).exists()
                ):
                    raise ValueError(
                        f"Unmanaged skill directory already exists: {Path(root) / identifier}"
                    )
            observed = _read(target)
            current = observed
            desired = sources.get(name)
            if managed_block:
                start, stop = _block(observed)
                current = observed[start:stop]
                observed_digest = _digest(current)
                desired = build_managed_block(desired.decode("utf-8")).encode().rstrip(b"\n")
                if b"\r\n" in current:
                    desired = desired.replace(b"\n", b"\r\n")
                desired = observed[:start] + desired + observed[stop:]
                accepted = (previous.get("block"), *pending.get("block", []))
            else:
                observed_digest = _digest(current)
                accepted = (previous.get(name), *pending.get(name, []))
                if (
                    current is not None
                    and desired is not None
                    and _digest(current) == _digest(desired)
                ):
                    desired = current
            if observed_digest not in accepted:
                raise ValueError(f"Managed file has local edits or is missing: {target}")
            if observed != desired:
                plan[target] = (target, observed, desired)
    return plan.values()


def _inventory(sources):
    managed = {name: _digest(data) for name, data in sources.items()}
    managed["block"] = _digest(
        build_managed_block(sources[_CORE].decode("utf-8")).encode().rstrip(b"\n")
    )
    return managed


def _hook(root, home):
    return {
        "hooks": [
            {
                "type": "command",
                "command": str(Path(sys.executable).absolute()),
                "args": [
                    "-I",
                    str(root / "auto_update.py"),
                    "--home",
                    str(home),
                    "check",
                    "--quiet",
                ],
                "timeout": 60,
            }
        ],
    }


def _update_hook(claude, entry, enabled):
    path = Path(claude) / "settings.json"
    settings = _load(path)
    if settings is None:
        settings = {}
    if not isinstance(settings, dict):
        raise ValueError(f"Expected an object in {path}")
    hooks = settings.get("hooks", {})
    if not isinstance(hooks, dict) or not isinstance(hooks.get("SessionStart", []), list):
        raise ValueError(f"Expected a SessionStart hook list in {path}")
    original = hooks.get("SessionStart", [])
    groups = []
    # Remove our exact handler and retain other handlers even if the user combined groups.
    handler = entry["hooks"][0]
    for group in original:
        if isinstance(group, dict) and isinstance(group.get("hooks"), list):
            remaining = [
                item
                for item in group["hooks"]
                if not isinstance(item, dict)
                or (item.get("command"), item.get("args")) != (handler["command"], handler["args"])
            ]
            if remaining == group["hooks"]:
                groups.append(group)
            elif remaining:
                groups.append({**group, "hooks": remaining})
        else:
            groups.append(group)
    if enabled:
        groups.append(entry)
    if groups == original:
        return
    if groups:
        hooks["SessionStart"] = groups
    else:
        hooks.pop("SessionStart", None)
    if hooks:
        settings["hooks"] = hooks
    else:
        settings.pop("hooks", None)
    _save(path, settings)


def enable(root, home, custom_home, agents, baseline):
    targets = {
        "antigravity": home / ".gemini" / "config" / "plugins" / "agent-standards",
        "claude": resolve_claude_dir(home, custom_home),
        "codex": resolve_codex_dir(home, custom_home),
    }
    sources = _sources(baseline)
    inventory = _inventory(sources)
    selected = {agent: str(targets[agent]) for agent in agents}
    # Verify the installed baseline before registering a hook or writing configuration.
    _plan(selected, inventory, {}, sources)
    with _lock(root) as acquired:
        if not acquired or (root / _STATE).exists():
            raise ValueError("Auto-update is enabled or busy. Disable it before reconfiguring.")
        for name in _BOOTSTRAP:
            source = Path(__file__).with_name(name)
            if source.parent != root:
                _atomic(root / name, source.read_bytes())
        entry = _hook(root, home)
        settings = {"targets": selected, "inventory": inventory, "claude_hook": entry}
        _save(root / _STATE, settings)
        try:
            if "claude" in selected:
                _update_hook(selected["claude"], entry, True)
        except (OSError, ValueError):
            (root / _STATE).unlink()
            raise


def disable(root, agents=None):
    path = root / _STATE
    if not path.is_file():
        return
    with _lock(root) as acquired:
        if not acquired:
            raise ValueError("Auto-update is busy. Try again after the active check.")
        settings = _settings(path)
        if settings is None:
            return
        targets = settings["targets"]
        selected = set(targets) if agents is None else set(agents) & targets.keys()
        if "claude" in selected:
            _update_hook(targets["claude"], settings["claude_hook"], False)
        for agent in selected:
            del targets[agent]
        if targets:
            _save(path, settings)
        else:
            path.unlink()


def check(root, *, force=False, offline=False):
    path = root / _STATE
    if not path.is_file():
        return "Auto-update is disabled."
    if offline or os.environ.get("AGENT_STANDARDS_OFFLINE") == "1":
        return "Offline. The installed standards remain available."
    with _lock(root) as acquired:
        if not acquired:
            return "An update check is already in progress."
        settings = _settings(path)
        if settings is None:
            return "Auto-update is disabled."
        now = int(time.time())
        checked = settings.get("last_attempt", 0)
        if type(checked) is not int:
            raise ValueError("Invalid managed update timestamp")
        if not force and 0 <= now - checked < _INTERVAL:
            return "Auto-update checked within the past 24 hours."
        settings["last_attempt"] = now
        _save(path, settings)
        from verified_source import latest

        with tempfile.TemporaryDirectory(prefix="stage-", dir=root) as temporary:
            staged = Path(temporary) / "source"
            revision = latest(settings.get("revision"), staged)
            if revision is None:
                return "Agent Standards is up to date."
            if not _SHA.fullmatch(revision):
                raise ValueError("Verified source returned an invalid revision")
            sources = _sources(staged)
            pending = settings.get("pending", {})
            plan = _plan(settings["targets"], settings["inventory"], pending, sources)
            next_inventory = _inventory(sources)
            # Keep both accepted hashes on disk before changing files. A later refresh
            # can finish an interrupted update without overwriting unrelated edits.
            names = settings["inventory"].keys() | next_inventory.keys() | pending.keys()
            settings["pending"] = {
                name: list(dict.fromkeys([*pending.get(name, []), next_inventory.get(name)]))
                for name in sorted(names)
            }
            _save(path, settings)
            for target, observed, desired in plan:
                if _read(target) != observed:
                    raise ValueError(f"Managed file changed during the update: {target}")
                if desired is None:
                    target.unlink()
                else:
                    _atomic(target, desired)
        settings.update(inventory=next_inventory, revision=revision)
        settings.pop("pending", None)
        _save(path, settings)
        return f"Updated Agent Standards to {revision}."


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path)
    commands = parser.add_subparsers(dest="action", required=True)
    setup = commands.add_parser("enable")
    setup.add_argument("--agents", nargs="+", choices=_AGENTS, default=["claude", "codex"])
    setup.add_argument("--baseline", type=Path, default=_ROOT)
    commands.add_parser("disable")
    for action in ("check", "refresh", "run"):
        command = commands.add_parser(action)
        command.add_argument("--offline", action="store_true")
        command.add_argument("--quiet", action="store_true")
        if action == "run":
            command.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    home = (args.home or Path.home()).resolve()
    root = control_dir(home)
    try:
        if args.action == "enable":
            enable(root, home, args.home is not None, args.agents, args.baseline.resolve())
            print(f"Auto-update enabled. Launcher: {root / 'auto_update.py'}")
            return 0
        if args.action == "disable":
            disable(root)
            print("Auto-update disabled.")
            return 0
        message = check(root, force=args.action == "refresh", offline=args.offline)
        if not args.quiet and args.action != "run":
            print(message)
    except (OSError, ValueError, RuntimeError, ImportError, sqlite3.Error) as error:
        if not getattr(args, "quiet", False):
            print(f"Agent Standards update: {error}", file=sys.stderr)
        if args.action == "check" and args.quiet:
            return 0
        if args.action != "run":
            return 1
    if args.action == "run":
        command = args.command[1:] if args.command[:1] == ["--"] else args.command
        if not command:
            parser.error("Supply a command after run --")
        executable = shutil.which(command[0])
        if executable is None:
            print(f"Command unavailable: {command[0]}", file=sys.stderr)
            return 127
        if os.name == "nt" and Path(executable).suffix.lower() in {".bat", ".cmd"}:
            print("Pass the executable behind this Windows shell shim.", file=sys.stderr)
            return 126
        try:
            return subprocess.run([executable, *command[1:]], check=False).returncode
        except OSError as error:
            print(error, file=sys.stderr)
            return 126
    return 0


if __name__ == "__main__":
    sys.exit(main())
