import ast
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from agents.patch_applier import PatchApplier


class FixValidator:

    def __init__(self):
        self.patch_applier = PatchApplier()

    def validate_fix(self, original_file, developer_response):

        path = Path(original_file)

        if not path.exists() or not path.is_file():
            return {
                "status": "ERROR",
                "message": "Original source file not found.",
                "original_modified": False
            }

        if not isinstance(developer_response, dict):
            return {
                "status": "REJECTED",
                "message": "Invalid developer response.",
                "original_modified": False
            }

        if developer_response.get("status") != "PROPOSAL_GENERATED":
            return {
                "status": "REJECTED",
                "message": "Developer did not generate a valid proposal.",
                "original_modified": False
            }

        # Support both DeveloperAgent and legacy response formats.
        proposed_diff = developer_response.get(
            "proposed_diff",
            developer_response.get("diff")
        )

        if not isinstance(proposed_diff, str) or not proposed_diff.strip():
            return {
                "status": "REJECTED",
                "message": "Proposed diff is missing.",
                "original_modified": False
            }

        # Apply the patch in memory only.
        patch_result = self.patch_applier.apply_patch(
            path,
            proposed_diff
        )

        if not isinstance(patch_result, dict):
            return {
                "status": "ERROR",
                "message": "Invalid patch application response.",
                "original_modified": False
            }

        if patch_result.get("status") != "PATCH_APPLIED":
            return {
                "status": "REJECTED",
                "message": patch_result.get(
                    "message",
                    "Patch application failed."
                ),
                "original_modified": False
            }

        corrected_code = patch_result.get("patched_code")

        if not isinstance(corrected_code, str):
            return {
                "status": "REJECTED",
                "message": "Patch did not produce valid source code.",
                "original_modified": False
            }

        # Step 1: Python syntax validation.
        try:
            ast.parse(corrected_code)

        except SyntaxError as error:
            return {
                "status": "REJECTED",
                "message": f"Python syntax error: {error}",
                "original_modified": False
            }

        # Step 2: Ruff static analysis.
        try:
            with tempfile.TemporaryDirectory() as temp_dir:

                temporary_file = Path(temp_dir) / path.name

                temporary_file.write_text(
                    corrected_code,
                    encoding="utf-8"
                )

                result = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "ruff",
                        "check",
                        str(temporary_file),
                        "--output-format",
                        "json"
                    ],
                    capture_output=True,
                    text=True,
                    timeout=60,
                    check=False
                )

                if result.returncode not in (0, 1):
                    return {
                        "status": "ERROR",
                        "message": result.stderr or "Ruff execution failed.",
                        "original_modified": False
                    }

                ruff_issues = json.loads(result.stdout)

        except subprocess.TimeoutExpired:
            return {
                "status": "ERROR",
                "message": "Ruff validation timed out.",
                "original_modified": False
            }

        except (OSError, json.JSONDecodeError) as error:
            return {
                "status": "ERROR",
                "message": str(error),
                "original_modified": False
            }

        # Step 3: Prepare change statistics.
        changes = list(patch_result.get("changes", []))

        added_lines = sum(
            line.startswith("+") and not line.startswith("+++")
            for line in changes
        )

        removed_lines = sum(
            line.startswith("-") and not line.startswith("---")
            for line in changes
        )

        # Step 4: Return validation report.
        return {
            "status": (
                "VALIDATION_PASSED"
                if not ruff_issues
                else "REVIEW_REQUIRED"
            ),
            "file": path.name,
            "syntax_valid": True,
            "ruff_issues": len(ruff_issues),
            "ruff_details": ruff_issues,
            "changes": {
                "added_lines": added_lines,
                "removed_lines": removed_lines,
                "diff": changes
            },
            "corrected_code": corrected_code,
            "original_modified": False
        }


if __name__ == "__main__":

    validator = FixValidator()

    sample_diff = """--- a/sample.py
+++ b/sample.py
@@ -1,2 +1,2 @@
 def calculate(a, b):
-    return a - b
+    return a + b
"""

    sample_response = {
        "status": "PROPOSAL_GENERATED",
        "file": "sample.py",
        "explanation": "Corrected the calculation.",
        "diff": sample_diff
    }

    with tempfile.TemporaryDirectory() as temp_dir:

        sample_file = Path(temp_dir) / "sample.py"

        sample_file.write_text(
            "def calculate(a, b):\n"
            "    return a - b\n",
            encoding="utf-8"
        )

        result = validator.validate_fix(
            sample_file,
            sample_response
        )

        print("\n===== DEVPROOF AI FIX VALIDATOR =====")
        print("Status:", result["status"])
        print("Syntax Valid:", result.get("syntax_valid"))
        print("Ruff Issues:", result.get("ruff_issues"))
        print("Original Modified:", result.get("original_modified"))

        if result.get("changes"):
            print("\nChanges:")
            print("\n".join(result["changes"]["diff"]))

        if result.get("message"):
            print("Message:", result["message"])