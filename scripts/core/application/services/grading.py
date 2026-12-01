"""Trusted grading-context validation and isolated exercise preparation."""

from __future__ import annotations

import re
import shutil
import stat
from pathlib import Path

from wireup import injectable

from ...application.config import COURSE_REPOSITORY
from ...domain.identity import StudentIdentity
from ...integrations.github.ports import GradingRepositoryPort
from ...integrations.github.repository_metadata import GitHubRepositoryMetadata


@injectable
class GradingContextResolver:
    """Resolve and validate a student PR before trusted grading checks it out."""

    def __init__(self, api: GradingRepositoryPort, course: str = COURSE_REPOSITORY):
        self.api = api
        self.course = course

    def resolve(self, number: int | str) -> dict[str, str]:
        pr = self.api.pull_request(self.course, int(number))
        repo = pr["head"].get("repo")
        if not repo or not GitHubRepositoryMetadata(repo).is_fork:
            raise ValueError("Expected a student fork submission.")
        username = StudentIdentity.validate(repo["owner"]["login"])
        if pr["base"]["ref"] != username or pr["user"]["login"].lower() != username.lower():
            raise ValueError("Submission must target its fork owner's username branch.")
        if not re.fullmatch(r"submit/week_\d{2}_[a-z0-9_]+", pr["head"]["ref"]):
            raise ValueError("Unexpected submission branch.")
        if not re.fullmatch(r"[a-f0-9]{40}", pr["head"]["sha"]):
            raise ValueError("Unexpected submission commit.")
        return {
            "head_repo": repo["full_name"],
            "head_sha": pr["head"]["sha"],
            "head_ref": pr["head"]["ref"],
            "pull_number": str(pr["number"]),
        }


class SubmissionPreparer:
    """Overlay only trusted exercise paths into the isolated grading workspace."""

    _head_ref = re.compile(r"submit/(week_\d{2}_[a-z0-9_]+)")
    _student_files = ("challenge.py", "practice.py")

    def prepare(self, course: Path, submission: Path, head_ref: str) -> str:
        match = self._head_ref.fullmatch(head_ref)
        if not match:
            raise ValueError("Expected a submit/week_XX_name submission branch.")
        week = match[1]
        target = course / "exercises" / week
        if not (target / "test_challenge.py").is_file():
            raise ValueError(f"No trusted challenge tests published for {week}.")
        for name in self._student_files:
            source = submission / "exercises" / week / name
            relative = source.relative_to(submission)
            current = submission
            for part in relative.parts:
                current /= part
                if current.is_symlink():
                    raise ValueError(f"Submission contains a symlink: {relative}")
            if not stat.S_ISREG(source.stat().st_mode):
                raise ValueError(f"Expected a regular exercise file: {relative}")
            shutil.copyfile(source, target / name)
        return week
