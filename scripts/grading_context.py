"""Dependency-free compatibility entry point for legacy grading workflows."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request

COURSE_REPOSITORY = "Krr0ptioN/acu-cse-101-pract-ce"
_SUBMISSION_REF = re.compile(r"submit/(week_\d{2}_[a-z0-9_]+)")
_COMMIT_SHA = re.compile(r"[a-f0-9]{40}")
_USERNAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?")
_RESERVED_BRANCHES = {"main", "workspace", "gh-pages"}


def _submission_context(pull_request: dict) -> dict[str, str]:
    """Validate a student PR and return the fields consumed by legacy workflows."""
    head = pull_request.get("head") or {}
    base = pull_request.get("base") or {}
    repo = head.get("repo") or {}
    owner = (repo.get("owner") or {}).get("login")
    username = pull_request.get("user", {}).get("login")
    head_ref = head.get("ref") or ""
    head_sha = head.get("sha") or ""

    if not repo.get("fork"):
        raise ValueError("Expected a student fork submission.")
    if not isinstance(owner, str) or not _USERNAME.fullmatch(owner):
        raise ValueError("Invalid student GitHub username.")
    if owner.casefold() in {name.casefold() for name in _RESERVED_BRANCHES}:
        raise ValueError(f"Username {owner} conflicts with a reserved course branch.")
    if base.get("ref") != owner or not isinstance(username, str) or username.casefold() != owner.casefold():
        raise ValueError("Submission must target its fork owner's username branch.")
    if not _SUBMISSION_REF.fullmatch(head_ref):
        raise ValueError("Unexpected submission branch.")
    if not _COMMIT_SHA.fullmatch(head_sha):
        raise ValueError("Unexpected submission commit.")
    number = pull_request.get("number")
    if type(number) is not int or number < 1:
        raise TypeError("Unexpected pull request number.")

    repository_name = repo.get("full_name")
    if not isinstance(repository_name, str) or repository_name.casefold() != (
        f"{owner}/acu-cse-101-pract-ce".casefold()
    ):
        raise ValueError("Unexpected student fork repository.")

    return {
        "head_repo": repository_name,
        "head_sha": head_sha,
        "head_ref": head_ref,
        "pull_number": str(number),
    }


def resolve_submission() -> int:
    """Resolve the PR using only Python's standard library (legacy workflow path)."""
    required = ("GH_TOKEN", "PR_NUMBER", "GITHUB_OUTPUT")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        print(f"Missing required environment variable(s): {', '.join(missing)}", file=sys.stderr)
        return 1

    number = os.environ["PR_NUMBER"]
    if not number.isdecimal():
        print("PR_NUMBER must be a positive integer.", file=sys.stderr)
        return 1

    request = urllib.request.Request(
        f"https://api.github.com/repos/{COURSE_REPOSITORY}/pulls/{number}",
        headers={
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "ACU-CSE-101-Grading",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            pull_request = json.loads(response.read())
        values = _submission_context(pull_request)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.writelines(f"{key}={value}\n" for key, value in values.items())
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, TypeError) as error:
        print(f"Could not resolve student submission: {error}", file=sys.stderr)
        return 1
    return 0


def main() -> int:
    return resolve_submission()


if __name__ == "__main__":
    raise SystemExit(main())
