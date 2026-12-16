import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path


class ApprovalAgent:

    def __init__(self, log_path="results/approval_log.json"):
        self.log_path = Path(log_path)

    @staticmethod
    def generate_hash(code):
        return hashlib.sha256(
            code.encode("utf-8")
        ).hexdigest()

    def request_approval(
        self,
        file_path,
        validation_report,
        regression_report,
        expected_original_code
    ):

        if not isinstance(validation_report, dict):
            return self.reject("Invalid validation report.")

        if not isinstance(regression_report, dict):
            return self.reject("Invalid regression report.")

        if not isinstance(expected_original_code, str):
            return self.reject("Invalid original source snapshot.")

        if validation_report.get("status") != "VALIDATION_PASSED":
            return self.reject("Fix validation did not pass.")

        if regression_report.get("status") != "PASSED":
            return self.reject("Regression testing did not pass.")

        corrected_code = validation_report.get("corrected_code")

        if not isinstance(corrected_code, str):
            return self.reject("Corrected code is missing.")

        if corrected_code == expected_original_code:
            return self.reject("No changes detected.")

        changes = validation_report.get("changes", {})

        if not isinstance(changes, dict):
            return self.reject("Invalid change report.")

        diff = changes.get("diff", [])

        if not isinstance(diff, list) or not diff:
            return self.reject("No valid proposed changes found.")

        # Generate hashes for the exact source and proposed fix.

        original_hash = self.generate_hash(
            expected_original_code
        )

        corrected_hash = self.generate_hash(
            corrected_code
        )

        print("\n===== DEVPROOF AI HUMAN APPROVAL =====")

        print("\nFile:", file_path)

        print("Added lines:", changes.get("added_lines", 0))
        print("Removed lines:", changes.get("removed_lines", 0))

        print("\nProposed Changes:")
        print("\n".join(str(line) for line in diff))

        print("\nValidation Status:", validation_report["status"])
        print("Regression Status:", regression_report["status"])

        print("\nOriginal SHA-256:", original_hash)
        print("Corrected SHA-256:", corrected_hash)

        while True:

            choice = input(
                "\nApprove this exact proposed fix? (yes/no): "
            ).strip().lower()

            if choice in {"yes", "no"}:
                break

            print("Invalid choice. Please enter yes or no.")

        approved = choice == "yes"

        result = {
            "file": str(file_path),
            "status": "APPROVED" if approved else "REJECTED",
            "approved": approved,
            "original_sha256": original_hash,
            "corrected_sha256": corrected_hash,
            "timestamp": datetime.now(UTC).isoformat()
        }

        try:
            self.save_decision(result)

        except (OSError, ValueError, json.JSONDecodeError) as error:

            return {
                "status": "ERROR",
                "message": f"Unable to save approval decision: {error}",
                "approved": approved
            }

        return result

    def save_decision(self, decision):

        self.log_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        records = []

        if self.log_path.exists():

            records = json.loads(
                self.log_path.read_text(encoding="utf-8")
            )

            if not isinstance(records, list):
                raise ValueError(
                    "Approval log must contain a JSON list."
                )

        records.append(decision)

        self.log_path.write_text(
            json.dumps(records, indent=4),
            encoding="utf-8"
        )

    @staticmethod
    def reject(message):

        return {
            "status": "REJECTED",
            "approved": False,
            "message": message
        }


if __name__ == "__main__":

    agent = ApprovalAgent()

    original_code = (
        "def calculate(a, b):\n"
        "    return a - b\n"
    )

    corrected_code = (
        "def calculate(a, b):\n"
        "    return a + b\n"
    )

    sample_validation = {
        "status": "VALIDATION_PASSED",
        "corrected_code": corrected_code,
        "changes": {
            "added_lines": 1,
            "removed_lines": 1,
            "diff": [
                "-    return a - b",
                "+    return a + b"
            ]
        }
    }

    sample_regression = {
        "status": "PASSED"
    }

    result = agent.request_approval(
        "sample.py",
        sample_validation,
        sample_regression,
        original_code
    )

    print("\nApproval Result:", result["status"])