"""The single infrastructure boundary for GitHub CLI and REST traffic."""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Annotated

from wireup import Inject, injectable

from .ports import GitHubRequestError

COURSE_REPOSITORY = "Krr0ptioN/acu-cse-101-pract-ce"


@injectable
class GitHubRunner:
    """Execute GitHub requests and CLI operations behind one injectable adapter."""

    API_ROOT = "https://api.github.com/"

    def __init__(self, repo_dir: Annotated[str | Path, Inject(config="repo_dir")] = ".", *,
                 token: Annotated[str | None, Inject(config="github_token")] = None,
                 executable: str | None = None, process_runner=subprocess.run,
                 opener=None):
        self.repo_dir = str(repo_dir)
        self.token = token or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        self.process_runner = process_runner
        self.opener = opener or urllib.request.urlopen
        self.executable = executable or shutil.which("gh")

    def execute(self, command):
        return command.execute(self)

    def request(self, path: str, method: str = "GET", data=None):
        url = urllib.parse.urljoin(self.API_ROOT, path.lstrip("/"))
        if method.upper() == "GET" and data:
            separator = "&" if "?" in url else "?"
            url += separator + urllib.parse.urlencode(data)
        request = urllib.request.Request(
            url,
            data=json.dumps(data).encode() if data is not None and method.upper() != "GET" else None,
            method=method.upper(),
            headers={
                **({"Authorization": f"Bearer {token}"} if (token := self.auth_token()) else {}),
                "Accept": "application/vnd.github+json",
                "Content-Type": "application/json",
                "User-Agent": "ACU-CSE-101",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        try:
            with self.opener(request, timeout=60) as response:
                body = response.read()
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as error:
            detail = error.read().decode().strip()
            raise GitHubRequestError(
                error.code, f"GitHub API returned {error.code}: {detail or error.reason}"
            ) from error

    def pages(self, path: str):
        separator = "&" if "?" in path else "?"
        page = 1
        while True:
            items = self.request(f"{path}{separator}per_page=100&page={page}")
            yield from items
            if len(items) < 100:
                break
            page += 1

    def run_cli(self, arguments: list[str], *, body: str | None = None) -> str:
        if self.executable:
            try:
                result = self.process_runner(
                    [self.executable, *arguments], cwd=self.repo_dir, input=body,
                    capture_output=True, text=True, check=False,
                )
                if result.returncode == 0:
                    return result.stdout.strip()
                detail = result.stderr.strip() or result.stdout.strip()
                if "authentication" not in detail.lower():
                    raise RuntimeError(detail or "GitHub CLI request failed.")
            except OSError:
                pass
        return self._rest_fallback(arguments, body)

    def auth_token(self) -> str | None:
        if self.token:
            return self.token
        if not self.executable:
            return None
        result = self.process_runner(
            [self.executable, "auth", "token"], cwd=self.repo_dir,
            capture_output=True, text=True, check=False,
        )
        return result.stdout.strip() if result.returncode == 0 else None

    def pull_request_file(self, repository: str, number: int, path: str) -> str | None:
        from urllib.parse import quote

        pull_request = self.request(f"repos/{repository}/pulls/{number}")
        commit = pull_request["head"]["sha"]
        encoded_path = quote(path, safe="/")
        try:
            contents = self.request(
                f"repos/{repository}/contents/{encoded_path}", data={"ref": commit}
            )
        except GitHubRequestError as error:
            if error.status_code == 404:
                return None
            raise
        if contents.get("encoding") != "base64":
            raise RuntimeError(f"Unsupported GitHub content encoding for {path}.")
        return base64.b64decode(contents["content"]).decode("utf-8")

    def _rest_fallback(self, arguments: list[str], body: str | None) -> str:
        if len(arguments) >= 2 and arguments[:2] == ["repo", "view"]:
            origin = arguments[2].replace(".git", "").strip()
            if "github.com/" in origin:
                slug = origin.split("github.com/")[-1]
            elif "github.com:" in origin:
                slug = origin.split("github.com:")[-1]
            else:
                slug = COURSE_REPOSITORY
            owner, name = [part for part in slug.split("/") if part][:2]
            repository = self.request(f"repos/{owner}/{name}")
            parent = repository.get("parent") or {}
            return json.dumps({
                "nameWithOwner": repository.get("full_name", f"{owner}/{name}"),
                "owner": {"login": repository.get("owner", {}).get("login", owner)},
                "parent": {
                    "owner": {"login": parent.get("owner", {}).get("login", "")},
                    "name": parent.get("name", ""),
                } if parent else None,
                "isFork": repository.get("fork", False),
            })

        if arguments and arguments[0] == "api":
            path, method, params = "", "GET", {}
            index = 1
            while index < len(arguments):
                if arguments[index] == "--method" and index + 1 < len(arguments):
                    method = arguments[index + 1].upper()
                    index += 2
                elif arguments[index] == "-f" and index + 1 < len(arguments):
                    key, value = arguments[index + 1].split("=", 1)
                    params[key] = value
                    index += 2
                elif not path and not arguments[index].startswith("-"):
                    path = arguments[index].lstrip("/")
                    index += 1
                else:
                    index += 1
            if not path:
                raise RuntimeError("GitHub API path is required.")
            result = self.request(path, method, params or None)
            return json.dumps(result, separators=(",", ":"))

        if len(arguments) >= 2 and arguments[:2] == ["pr", "create"]:
            options = self._parse_options(arguments[2:])
            if not self.token:
                raise RuntimeError("GitHub authentication is required to submit.")
            payload = {
                "title": options.get("--title", ""), "head": options.get("--head", ""),
                "base": options.get("--base", "main"),
                "body": Path(options["--body-file"]).read_text() if options.get("--body-file") else body or "",
            }
            response = self.request(
                f"repos/{options.get('--repo', COURSE_REPOSITORY)}/pulls", "POST", payload
            )
            return response.get("html_url", "")

        if len(arguments) >= 2 and arguments[:2] == ["pr", "edit"]:
            options = self._parse_options(arguments[3:])
            repo = options.get("--repo", COURSE_REPOSITORY)
            payload = {"base": options["--base"]} if options.get("--base") else {}
            response = self.request(
                f"repos/{repo}/pulls/{arguments[2]}", "PATCH", payload
            )
            return response.get("html_url", "")
        if not self.token:
            raise RuntimeError("GitHub CLI is unavailable and no GitHub token is configured.")
        raise RuntimeError(f"Unsupported gh command: {arguments}")

    @staticmethod
    def _parse_options(arguments: list[str]) -> dict[str, str]:
        options = {}
        index = 0
        while index < len(arguments):
            if arguments[index].startswith("--") and index + 1 < len(arguments):
                options[arguments[index]] = arguments[index + 1]
                index += 2
            else:
                index += 1
        return options

    def configure_git(self, username: str) -> None:
        if not self.executable:
            return
        identity = self.process_runner(
            [self.executable, "api", "user", "--jq", ".login"], cwd=self.repo_dir,
            capture_output=True, text=True, check=False,
        )
        if identity.returncode or identity.stdout.strip().lower() != username.lower():
            env = os.environ.copy()
            env.pop("GH_TOKEN", None)
            env.pop("GITHUB_TOKEN", None)
            switched = self.process_runner(
                [self.executable, "auth", "switch", "--user", username], cwd=self.repo_dir,
                env=env, capture_output=True, text=True, check=False,
            )
            if switched.returncode:
                detail = switched.stderr.strip() or switched.stdout.strip()
                raise RuntimeError(
                    f"GitHub CLI is not authenticated as the fork owner '{username}'. "
                    f"Run `gh auth login` as {username}, then retry."
                    + (f"\n{detail}" if detail else "")
                )
            os.environ.pop("GH_TOKEN", None)
            os.environ.pop("GITHUB_TOKEN", None)
        configured = self.process_runner(
            [self.executable, "auth", "setup-git"], cwd=self.repo_dir,
            capture_output=True, text=True, check=False,
        )
        if configured.returncode:
            detail = configured.stderr.strip() or configured.stdout.strip()
            raise RuntimeError(
                "Could not configure Git to use GitHub CLI credentials. "
                "Run `gh auth login` and `gh auth setup-git`, then retry."
                + (f"\n{detail}" if detail else "")
            )
