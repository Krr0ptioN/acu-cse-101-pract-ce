"""Verify pull requests using trusted course tests in an isolated directory."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Annotated

from wireup import Inject, injectable

from ..github.ports import PullRequestFilesRepositoryPort
from .ports import PullRequestVerifierPort


@injectable
class LocalChallengeVerifier:
    """Fetch student exercise files through the GitHub repository adapter and test them."""

    def __init__(self, course_dir: Annotated[Path, Inject(config="repo_dir")],
                 repository: Annotated[str, Inject(config="pull_request_repository")],
                 github: PullRequestFilesRepositoryPort, process_runner=subprocess.run):
        self.course_dir = Path(course_dir)
        self.repository = repository
        self.github = github
        self.process_runner = process_runner

    def verify(self, number: int, week: str) -> tuple[bool, str]:
        trusted_week = self.course_dir / "exercises" / week
        trusted_test = trusted_week / "test_challenge.py"
        if not trusted_test.is_file():
            return False, f"Trusted test file {trusted_test} does not exist."
        with tempfile.TemporaryDirectory(prefix=f"verify-pr-{number}-") as temp:
            root = Path(temp)
            shutil.copytree(trusted_week, root / "exercises" / week)
            self._copy_pytest_config(root)
            self._copy_student_files(number, week, root)
            return self._run_tests(root, week)

    def _copy_pytest_config(self, destination: Path) -> None:
        config = self.course_dir / "pytest.ini"
        if config.is_file():
            shutil.copyfile(config, destination / "pytest.ini")

    def _copy_student_files(self, number: int, week: str, destination: Path) -> None:
        for filename in ("challenge.py", "practice.py"):
            path = f"exercises/{week}/{filename}"
            contents = self.github.pull_request_file(self.repository, number, path)
            if contents:
                (destination / path).write_text(contents, encoding="utf-8")

    def _run_tests(self, root: Path, week: str) -> tuple[bool, str]:
        target = root / "exercises" / week / "test_challenge.py"
        result = self.process_runner(
            [sys.executable, "-m", "pytest", "-v", str(target)],
            cwd=root, capture_output=True, text=True, check=False,
        )
        return result.returncode == 0, result.stdout.strip() or result.stderr.strip()


@injectable
def provide_pull_request_verifier(
    verifier: LocalChallengeVerifier,
) -> PullRequestVerifierPort:
    return verifier
