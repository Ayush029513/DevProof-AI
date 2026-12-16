import ast
import hashlib
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path


class SafeFileApplier:

    @staticmethod
    def generate_hash(code):
        return hashlib.sha256(
            code.encode("utf-8")
        ).hexdigest()

    def apply_fix(
        self,
        original_file,
        validation_report,
        regression_report,
        approval_report,
        expected_original_code
    ):

        path = Path(original_file).resolve()

        if not path.exists() or not path.is_file():
            return {
                "status": "ERROR",
                "message": "Original source file not found.",
                "file_modified": False
            }

        if not isinstance(validation_report, dict):
            return self.reject("Invalid validation report.")

        if not isinstance(regression_report, dict):
            return self.reject("Invalid regression report.")

        if not isinstance(approval_report, dict):
            return self.reject("Invalid approval report.")

        if validation_report.get("status") != "VALIDATION_PASSED":
            return self.reject("Fix validation did not pass.")

        if regression_report.get("status") != "PASSED":
            return self.reject("Regression testing did not pass.")

        if (
            approval_report.get("status") != "APPROVED"
            or approval_report.get("approved") is not True
        ):
            return self.reject("Human approval is required.")

        if not isinstance(expected_original_code, str):
            return self.reject("Invalid original source snapshot.")

        corrected_code = validation_report.get("corrected_code")

        if not isinstance(corrected_code, str):
            return self.reject("Corrected code is missing.")

        if corrected_code == expected_original_code:
            return self.reject("No changes detected.")

        # Verify approval hashes.

        original_hash = self.generate_hash(
            expected_original_code
        )

        corrected_hash = self.generate_hash(
            corrected_code
        )

        if approval_report.get("original_sha256") != original_hash:
            return self.reject(
                "Original source hash does not match approval."
            )

        if approval_report.get("corrected_sha256") != corrected_hash:
            return self.reject(
                "Corrected code hash does not match approval."
            )

        # Validate corrected Python syntax.

        try:
            ast.parse(corrected_code)

        except SyntaxError as error:
            return self.reject(
                f"Corrected code contains a syntax error: {error}"
            )

        # Read original file.

        try:
            current_code = path.read_text(encoding="utf-8")

        except (OSError, UnicodeDecodeError) as error:
            return {
                "status": "ERROR",
                "message": str(error),
                "file_modified": False
            }

        if current_code != expected_original_code:
            return self.reject(
                "Original file changed after validation. "
                "Fix application cancelled."
            )

        backup_path = path.with_name(
            path.name + "."
            + datetime.now(UTC).strftime("%Y%m%d_%H%M%S_%f")
            + ".bak"
        )

        temporary_path = None

        try:

            backup_path.write_bytes(path.read_bytes())

            original_permissions = path.stat().st_mode

            file_descriptor, temporary_name = tempfile.mkstemp(
                prefix=f".{path.name}.",
                suffix=".tmp",
                dir=path.parent
            )

            temporary_path = Path(temporary_name)

            with os.fdopen(
                file_descriptor,
                "w",
                encoding="utf-8",
                newline=""
            ) as temporary_file:

                temporary_file.write(corrected_code)
                temporary_file.flush()
                os.fsync(temporary_file.fileno())

            os.chmod(
                temporary_path,
                original_permissions
            )

            latest_code = path.read_text(
                encoding="utf-8"
            )

            if latest_code != expected_original_code:
                return self.reject(
                    "Original file changed before replacement."
                )

            os.replace(
                temporary_path,
                path
            )

            temporary_path = None

            return {
                "status": "FIX_APPLIED",
                "file": str(path),
                "backup": str(backup_path),
                "file_modified": True,
                "approval_status": "APPROVED",
                "validation_status": "VALIDATION_PASSED",
                "regression_status": "PASSED",
                "original_sha256": original_hash,
                "corrected_sha256": corrected_hash,
                "message": "Approved fix successfully applied."
            }

        except OSError as error:

            return {
                "status": "ERROR",
                "message": str(error),
                "backup": str(backup_path),
                "file_modified": False
            }

        finally:

            if temporary_path and temporary_path.exists():

                try:
                    temporary_path.unlink()

                except OSError:
                    pass

    @staticmethod
    def reject(message):

        return {
            "status": "REJECTED",
            "message": message,
            "file_modified": False
        }


if __name__ == "__main__":

    agent = SafeFileApplier()

    print("===== DEVPROOF AI SAFE FILE APPLIER =====")
    print("Hash-based approval verification enabled.")
    print("Original files require validation, regression")
    print("testing and exact human approval before modification.")