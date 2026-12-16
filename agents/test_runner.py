import json
import subprocess
import sys
from pathlib import Path


class TestRunner:

    def run_tests(self, repository_path="."):

        print("\n===== DEVPROOF AI TEST RUNNER =====")

        try:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    repository_path,
                    "-v",
                    "--tb=short"
                ],
                capture_output=True,
                text=True,
                timeout=120,
                check=False
            )

            report = {
                "return_code": result.returncode,
                "passed": result.returncode == 0,
                "output": result.stdout,
                "errors": result.stderr
            }

        except subprocess.TimeoutExpired:
            report = {
                "return_code": -1,
                "passed": False,
                "output": "",
                "errors": "Test execution timed out."
            }

        except OSError as error:
            report = {
                "return_code": -1,
                "passed": False,
                "output": "",
                "errors": str(error)
            }

        output_dir = Path("results")
        output_dir.mkdir(exist_ok=True)

        report_path = output_dir / "test_report.json"

        with open(
            report_path,
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(report, file, indent=4)

        print("\nTest Execution Results:")
        print(report["output"])

        if report["errors"]:
            print(report["errors"])

        print(
            "\nTest Status:",
            "PASSED" if report["passed"] else "FAILED"
        )

        print("\nReport saved:", report_path)


if __name__ == "__main__":

    runner = TestRunner()

    runner.run_tests(".")