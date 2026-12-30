"""Add templates/agents-defects.md to the AGENTS.md of every repository of an owner.

Each repository gets one pull request. Forks, archived and empty repositories are left out.
The script needs an authenticated GitHub CLI and no clones. It only lists the changes
unless --submit is given, and a second run skips repositories that are up to date.

    python scripts/sync_repo_rules.py --owner M-Colley --exclude "*-archive"
    python scripts/sync_repo_rules.py --owner M-Colley --exclude "*-archive" --submit
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from fnmatch import fnmatch
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "agents-defects.md"
START = "<!-- agent-standards:defects:start -->"
END = "<!-- agent-standards:defects:end -->"
BLOCK_RE = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
BRANCH = "docs/agent-defect-rules"
TITLE = "Tell agents to report and fix the defects they encounter"
BODY = """## What this changes

`AGENTS.md` now tells agents to prepare a fix for every defect that they encounter. An agent \
first creates an issue and then a pull request with a reproducible example. The same applies to \
upstream packages that an agent uses through this repository, if the policy of the upstream \
project allows contributions from agents.

The instruction is included so that the whole ecosystem improves: a defect that one project \
finds gets fixed for every project that depends on the same code.

## Source

The text comes from `templates/agents-defects.md` in \
[agent-standards](https://github.com/M-Colley/agent-standards). `scripts/sync_repo_rules.py` \
updates it between the two markers.
"""


class GhError(RuntimeError):
    """A failed GitHub CLI call."""


def gh(*args: str, payload: dict[str, object] | None = None) -> str:
    """Run the GitHub CLI, with payload as the JSON request body, and return its output."""
    command = ["gh", *args, *(["--input", "-"] if payload is not None else [])]
    data = None if payload is None else json.dumps(payload)
    done = subprocess.run(command, input=data, capture_output=True, encoding="utf-8", check=False)
    if done.returncode:
        raise GhError(" ".join((done.stderr + done.stdout).split()))
    if payload is not None:
        time.sleep(1)  # GitHub asks for a pause of one second between writes.
    return done.stdout


def read_file(repo: str, path: str, ref: str) -> tuple[str, str | None]:
    """Return the text and blob SHA of a file, or an empty text and None if it is missing."""
    try:
        item = json.loads(gh("api", f"repos/{repo}/contents/{path}?ref={ref}"))
    except GhError as error:
        if "HTTP 404" in str(error):
            return "", None
        raise
    if item["type"] != "file":
        raise GhError(f"{path} is a {item['type']}")
    return base64.b64decode(item["content"]).decode("utf-8"), item["sha"]


def with_rules(text: str, section: str) -> str:
    """Return AGENTS.md with the current section, replaced in place or appended."""
    newline = "\r\n" if "\r\n" in text else "\n"
    block = f"{START}\n{section.strip()}\n{END}".replace("\n", newline)
    if BLOCK_RE.search(text):
        return BLOCK_RE.sub(lambda _: block, text, count=1)
    head = text.rstrip() or "# Instructions for agents"
    return f"{head}{newline * 2}{block}{newline}"


def with_import(text: str) -> str:
    """Return CLAUDE.md with an import of AGENTS.md, because Claude Code reads CLAUDE.md."""
    if not text.strip() or "AGENTS.md" in text:
        return text
    newline = "\r\n" if "\r\n" in text else "\n"
    return f"{text.rstrip()}{newline * 2}@AGENTS.md{newline}"


def sync(repo: str, base: str, section: str, args: argparse.Namespace) -> str:
    """Bring one repository up to date and return a one-line result."""
    changes = {}
    for path, update in (
        ("AGENTS.md", lambda text: with_rules(text, section)),
        ("CLAUDE.md", with_import),
    ):
        old, _ = read_file(repo, path, base)
        new = update(old)
        if new != old:
            changes[path] = new
    if not changes:
        return "up to date"
    owner = repo.split("/")[0]
    pulls = json.loads(gh("api", f"repos/{repo}/pulls?state=open&head={owner}:{BRANCH}"))
    if pulls:
        return f"open already: {pulls[0]['html_url']}"
    if not args.submit:
        return f"would change {', '.join(changes)}"

    head = json.loads(gh("api", f"repos/{repo}/git/ref/heads/{base}"))["object"]["sha"]
    ref = {"ref": f"refs/heads/{BRANCH}", "sha": head}
    try:
        gh("api", f"repos/{repo}/git/refs", payload=ref)
    except GhError as error:
        # An interrupted run can leave the branch without a pull request.
        if "already exists" not in str(error):
            raise
    for path, text in changes.items():
        current, sha = read_file(repo, path, BRANCH)
        if current == text:
            continue
        message = TITLE if path == "AGENTS.md" else "Import AGENTS.md in CLAUDE.md"
        content = base64.b64encode(text.encode("utf-8")).decode("ascii")
        request: dict[str, object] = {
            "message": "\n\n".join(part for part in (message, args.trailer) if part),
            "content": content,
            "branch": BRANCH,
        }
        if sha:
            request["sha"] = sha
        gh("api", "-X", "PUT", f"repos/{repo}/contents/{path}", payload=request)
    header = args.header.read_text(encoding="utf-8").strip() + "\n\n" if args.header else ""
    footer = "\n" + args.footer.read_text(encoding="utf-8") if args.footer else ""
    pull = json.loads(
        gh(
            "api",
            f"repos/{repo}/pulls",
            payload={
                "title": TITLE,
                "head": BRANCH,
                "base": base,
                "body": header + BODY + footer,
            },
        )
    )
    gh("api", f"repos/{repo}/issues/{pull['number']}/assignees", payload={"assignees": [owner]})
    return f"opened: {pull['html_url']}"


def main() -> int:
    """Synchronize all selected repositories."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--owner", required=True)
    parser.add_argument("--only", nargs="*", default=["*"], help="name patterns to include")
    parser.add_argument("--exclude", nargs="*", default=[], help="name patterns to leave out")
    parser.add_argument("--visibility", choices=("public", "private"))
    parser.add_argument("--header", type=Path, help="text file for the start of the description")
    parser.add_argument("--footer", type=Path, help="text file for the end of the description")
    parser.add_argument("--trailer", default="", help="trailer lines for the commits")
    parser.add_argument("--submit", action="store_true", help="push and open the pull requests")
    args = parser.parse_args()

    fields = "name,defaultBranchRef,isEmpty,visibility"
    listing = ["repo", "list", args.owner, "--source", "--no-archived", "--limit", "1000"]
    if args.visibility:
        listing += ["--visibility", args.visibility]
    repos = [
        (f"{args.owner}/{item['name']}", item["defaultBranchRef"]["name"])
        for item in json.loads(gh(*listing, "--json", fields))
        if not item["isEmpty"]
        and any(fnmatch(item["name"], pattern) for pattern in args.only)
        and not any(fnmatch(item["name"], pattern) for pattern in args.exclude)
    ]
    section = TEMPLATE.read_text(encoding="utf-8")

    def run(item: tuple[str, str]) -> tuple[str, str]:
        try:
            return item[0], sync(*item, section, args)
        except GhError as error:
            return item[0], f"FAILED: {error}"

    # GitHub limits how fast one account may create content, so submissions run one by one.
    with ThreadPoolExecutor(max_workers=1 if args.submit else 8) as pool:
        results = list(pool.map(run, sorted(repos)))
    for repo, result in results:
        print(f"{repo}\t{result}")
    return int(any(result.startswith("FAILED") for _, result in results))


if __name__ == "__main__":
    raise SystemExit(main())
