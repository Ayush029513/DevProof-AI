import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import ClassVar


class RegressionTester:

    IGNORE_DIRS: ClassVar[set[str]] = {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
        ".pytest_cache",
        "dist",
        "build",
    }

    def __init__(self, timeout=120):
        self.timeout = timeout

    def create_project_copy(self, repository, destination):

        shutil.copytree(
            repository,
            destination,
            ignore=shutil.ignore_patterns(*self.IGNORE_DIRS)
        )

    def run_tests_in_copy(
        self,
        repository,
        test_node_ids=None
    ):

        command = [
            sys.executable,
            "-m",
            "pytest",
            "-v",
            "--tb=short",
        ]

        if test_node_ids:
            command.extend(test_node_ids)

        try:
            result = subprocess.run(
                command,
                cwd=repository,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False
            )

            return {
                "status": (
                    "PASSED"
                    if result.returncode == 0
                    else "FAILED"
                ),
                "passed": result.returncode == 0,
                "return_code": result.returncode,
                "output": result.stdout + "\n" + result.stderr,
                "targeted": bool(test_node_ids),
                "tests_requested": test_node_ids or [],
            }

        except subprocess.TimeoutExpired:
            return {
                "status": "TIMEOUT",
                "passed": False,
                "message": "Test execution timed out.",
                "targeted": bool(test_node_ids),
            }

        except OSError as error:
            return {
                "status": "ERROR",
                "passed": False,
                "message": str(error),
                "targeted": bool(test_node_ids),
            }

    def run_tests(self, repository_path):

        repository = Path(repository_path).resolve()

        if not repository.is_dir():
            return {
                "status": "ERROR",
                "passed": False,
                "message": "Invalid repository directory."
            }

        try:
            with tempfile.TemporaryDirectory() as temp_dir:

                test_project = Path(temp_dir) / "project"

                self.create_project_copy(
                    repository,
                    test_project
                )

                return self.run_tests_in_copy(test_project)

        except OSError as error:
            return {
                "status": "ERROR",
                "passed": False,
                "message": str(error)
            }

    def run_updated_tests(
        self,
        repository_path,
        relative_file,
        corrected_code
    ):

        return self._run_updated_tests(
            repository_path,
            relative_file,
            corrected_code,
            test_node_ids=None
        )

    def run_targeted_tests(
        self,
        repository_path,
        relative_file,
        corrected_code,
        test_context
    ):
        """
        Run only tests related to the proposed source correction.
        """

        repository = Path(repository_path).resolve()

        if not repository.is_dir():
            return {
                "status": "ERROR",
                "passed": False,
                "message": "Invalid repository directory."
            }

        if not isinstance(test_context, list) or not test_context:
            return {
                "status": "ERROR",
                "passed": False,
                "message": "No related test context provided."
            }

        test_node_ids = []

        for context in test_context:

            if not isinstance(context, dict):
                continue

            test_file = context.get("test_file")
            test_name = context.get("test_name")

            if not isinstance(test_file, str):
                continue

            if not isinstance(test_name, str):
                continue

            if not test_name.startswith("test_"):
                continue

            test_path = (repository / test_file).resolve()

            if not test_path.is_relative_to(repository):
                continue

            if not test_path.is_file():
                continue

            relative_test = test_path.relative_to(
                repository
            )

            node_id = f"{relative_test.as_posix()}::{test_name}"

            if node_id not in test_node_ids:
                test_node_ids.append(node_id)

        if not test_node_ids:
            return {
                "status": "ERROR",
                "passed": False,
                "message": "No valid test functions found."
            }

        return self._run_updated_tests(
            repository,
            relative_file,
            corrected_code,
            test_node_ids
        )

    def _run_updated_tests(
        self,
        repository_path,
        relative_file,
        corrected_code,
        test_node_ids=None
    ):

        repository = Path(repository_path).resolve()

        if not repository.is_dir():
            return {
                "status": "ERROR",
                "passed": False,
                "message": "Invalid repository directory."
            }

        target = (repository / relative_file).resolve()

        if not target.is_relative_to(repository):
            return {
                "status": "ERROR",
                "passed": False,
                "message": "File path is outside the repository."
            }

        if not target.is_file():
            return {
                "status": "ERROR",
                "passed": False,
                "message": "Target source file not found."
            }

        if not isinstance(corrected_code, str):
            return {
                "status": "ERROR",
                "passed": False,
                "message": "Invalid corrected code."
            }

        try:
            with tempfile.TemporaryDirectory() as temp_dir:

                test_project = Path(temp_dir) / "project"

                self.create_project_copy(
                    repository,
                    test_project
                )

                updated_file = test_project / relative_file

                updated_file.write_text(
                    corrected_code,
                    encoding="utf-8"
                )

                return self.run_tests_in_copy(
                    test_project,
                    test_node_ids=test_node_ids
                )

        except OSError as error:
            return {
                "status": "ERROR",
                "passed": False,
                "message": str(error)
            }

    def compare_results(self, baseline, updated):

        if (
            baseline.get("status") not in {"PASSED", "FAILED"}
            or updated.get("status") not in {"PASSED", "FAILED"}
        ):
            return {
                "status": "INCONCLUSIVE",
                "message": "Both test runs must complete."
            }

        if baseline["passed"] and updated["passed"]:
            status = "PASSED"
            message = "Updated code passes the existing test suite."

        elif baseline["passed"] and not updated["passed"]:
            status = "REGRESSION_DETECTED"
            message = "Updated code introduced test failures."

        elif not baseline["passed"] and updated["passed"]:
            status = "IMPROVED"
            message = "Updated code passes where baseline failed."

        else:
            status = "INCONCLUSIVE"
            message = "Both versions have failing tests."

        return {
            "status": status,
            "message": message,
            "baseline_passed": baseline["passed"],
            "updated_passed": updated["passed"],
        }

    def save_report(
        self,
        report,
        output_path="results/regression_report.json"
    ):

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        path.write_text(
            json.dumps(report, indent=4),
            encoding="utf-8"
        )

        return str(path)


if __name__ == "__main__":

    tester = RegressionTester()

    print("\n===== DEVPROOF AI REGRESSION TESTER =====")

    baseline = tester.run_tests(".")

    print("Baseline status:", baseline["status"])

    source_file = Path("core/repository_scanner.py")

    corrected_code = source_file.read_text(
        encoding="utf-8"
    )

    updated = tester.run_updated_tests(
        ".",
        "core/repository_scanner.py",
        corrected_code
    )

    print("Updated status:", updated["status"])

    comparison = tester.compare_results(
        baseline,
        updated
    )

    print("Comparison:", comparison["status"])
    print(comparison["message"])