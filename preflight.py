"""Check a committed README against the same Git tree, without fetching URLs."""
import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import shlex
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt


@dataclass(frozen=True)
class Finding:
    line: int
    rule: str
    message: str


def github_name(value):
    match = re.fullmatch(
        r"(?:https?://github\.com/|git@github\.com:|ssh://git@github\.com/)"
        r"([a-z0-9_.-]+/[a-z0-9_.-]+?)(?:\.git)?/?", value, re.I
    )
    return match[1] if match else None


def clone_target(arguments):
    """Stop at the first positional argument. Skip unknown options conservatively."""
    try:
        args = iter(shlex.split(arguments))
    except ValueError:
        return None
    values = {"--depth", "-b", "--branch", "--filter", "--origin", "-o",
              "-c", "--config", "--shallow-since", "--shallow-exclude"}
    flags = {"--single-branch", "--no-single-branch", "--recursive",
             "--recurse-submodules", "--no-tags", "--no-checkout", "-n",
             "--bare", "--mirror", "--quiet", "-q", "--verbose", "-v", "--sparse"}
    for arg in args:
        if arg == "--":
            return next(args, None)
        if arg in values:
            next(args, None)
        elif arg in flags or ("=" in arg and arg.partition("=")[0] in values):
            continue
        elif arg.startswith("-"):
            return None
        else:
            return arg
    return None


def clones(block, first, repo):
    for line, command in enumerate(block.splitlines(), first):
        match = re.match(r"^\s*(?:\$\s+)?git\s+clone\s+(.+)", command)
        if not match:
            continue
        target = clone_target(match[1])
        if not target:
            continue
        name = github_name(target)
        if target.startswith(("<", "$")) or (
            name and name.split("/")[0].lower() in {"yourusername", "your-username", "your-org"}
        ):
            yield Finding(line, "placeholder", "Replace the example clone URL.")
        elif name and repo and name.lower() != repo.lower():
            yield Finding(line, "clone", f"Clones {name}, expected {repo}.")


def audit(text, files, readme, repo):
    paths = set(files)
    for file in files:
        paths.update(str(p) for p in PurePosixPath(file).parents)
    folded = {p.casefold(): p for p in sorted(paths)}
    parser = MarkdownIt("commonmark").enable("table")
    for block in parser.parse(text):
        line = block.map[0] + 1 if block.map else 1
        if block.type in ("fence", "code_block"):
            yield from clones(block.content, line + int(block.type == "fence"), repo)
        if block.type != "inline":
            continue
        for child in block.children or []:
            if child.type not in ("link_open", "image"):
                continue
            href = child.attrGet("href") or child.attrGet("src") or ""
            if not href or href.startswith(("#", "/", "?")):
                continue
            try:
                parsed = urlsplit(href)
            except ValueError:
                yield Finding(line, "malformed", "Invalid link target.")
                continue
            if parsed.scheme or parsed.netloc:
                continue
            path = posixpath.normpath(posixpath.join(
                posixpath.dirname(readme), unquote(parsed.path)
            ))
            if path in paths:
                continue
            actual = folded.get(path.casefold())
            if actual:
                yield Finding(line, "case", f"Use {actual!r} instead of {path!r}.")
            else:
                yield Finding(line, "missing", f"No committed path {path!r}.")


def inspect(root, readme, repo):
    def git(*args):
        return subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, check=True
        ).stdout.decode("utf-8", "replace")

    commit = git("rev-parse", "--verify", "HEAD").strip()
    files = set(git("ls-tree", "-rz", "--name-only", commit).strip("\0").split("\0"))
    if readme not in files:
        raise ValueError(f"{readme!r} is absent from HEAD. Check the name or use --readme.")
    if not repo:
        try:
            repo = github_name(git("config", "--get", "remote.origin.url").strip())
        except subprocess.CalledProcessError:
            pass
    text = git("cat-file", "blob", f"{commit}:{readme}").lstrip("\ufeff")
    return list(audit(text, files, readme, repo)), repo


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", default=".", type=Path)
    parser.add_argument("--repo", help="expected owner/name, defaults to GitHub origin")
    parser.add_argument("--readme", default="README.md", help="path from repository root")
    parser.add_argument("--json", action="store_true", help="emit a JSON report")
    args = parser.parse_args(argv)
    if args.repo and not re.fullmatch(r"[\w.-]+/[\w.-]+", args.repo):
        parser.error("--repo expects owner/name")
    try:
        issues, repo = inspect(args.directory, args.readme, args.repo)
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        print(f"Cannot check README: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"readme": args.readme, "repo": repo,
                          "findings": [asdict(i) for i in issues]}))
    else:
        if not repo:
            print("No GitHub origin. Use --repo owner/name for clone comparisons.", file=sys.stderr)
        for i in issues:
            print(f"{args.readme}:{i.line} [{i.rule}] {i.message}")
        print(f"{len(issues)} finding(s) in {args.readme} at HEAD")
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
