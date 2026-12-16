import difflib
import re
import tempfile
from pathlib import Path


class PatchApplier:

    NO_NEWLINE_MARKER = "\\ No newline at end of file"

    def apply_patch(self, original_file, proposed_diff):

        path = Path(original_file)

        if not path.exists() or not path.is_file():
            return {
                "status": "ERROR",
                "message": "Original source file not found.",
                "original_modified": False
            }

        if not isinstance(proposed_diff, str) or not proposed_diff.strip():
            return {
                "status": "REJECTED",
                "message": "Invalid or empty patch.",
                "original_modified": False
            }

        try:
            original_code = path.read_text(encoding="utf-8")

        except (OSError, UnicodeDecodeError) as error:
            return {
                "status": "ERROR",
                "message": str(error),
                "original_modified": False
            }

        diff_lines = proposed_diff.splitlines()

        if (
            len(diff_lines) < 3
            or diff_lines[0] != f"--- a/{path.name}"
            or diff_lines[1] != f"+++ b/{path.name}"
        ):
            return {
                "status": "REJECTED",
                "message": "Invalid patch headers.",
                "original_modified": False
            }

        try:
            patched_code = self.apply_unified_diff(
                original_code,
                diff_lines[2:]
            )

        except ValueError as error:
            return {
                "status": "REJECTED",
                "message": str(error),
                "original_modified": False
            }

        # Verify patched code using a temporary file.
        try:
            with tempfile.TemporaryDirectory() as temp_dir:

                temporary_file = Path(temp_dir) / path.name

                temporary_file.write_text(
                    patched_code,
                    encoding="utf-8",
                    newline=""
                )

                # Python 3.12 compatible file reading.
                with temporary_file.open(
                    "r",
                    encoding="utf-8",
                    newline=""
                ) as file:
                    verified_code = file.read()

                if verified_code != patched_code:
                    return {
                        "status": "REJECTED",
                        "message": "Temporary patch verification failed.",
                        "original_modified": False
                    }

        except OSError as error:
            return {
                "status": "ERROR",
                "message": str(error),
                "original_modified": False
            }

        diff_report = list(
            difflib.unified_diff(
                original_code.splitlines(),
                patched_code.splitlines(),
                fromfile="original",
                tofile="patched",
                lineterm=""
            )
        )

        return {
            "status": "PATCH_APPLIED",
            "original_file": str(path),
            "patched_code": patched_code,
            "changes": diff_report,
            "original_modified": False
        }

    @staticmethod
    def apply_unified_diff(original_code, diff_lines):

        source_lines = original_code.splitlines(keepends=True)

        result = []
        source_index = 0
        diff_index = 0
        hunk_count = 0

        while diff_index < len(diff_lines):

            header = diff_lines[diff_index]

            match = re.fullmatch(
                r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?:.*)",
                header
            )

            if not match:
                raise ValueError("Invalid unified diff hunk header.")

            old_start = int(match.group(1))
            old_count = int(match.group(2) or 1)
            new_count = int(match.group(4) or 1)

            target_index = (
                old_start
                if old_count == 0
                else old_start - 1
            )

            if (
                target_index < source_index
                or target_index > len(source_lines)
            ):
                raise ValueError("Invalid hunk position.")

            result.extend(source_lines[source_index:target_index])
            source_index = target_index

            diff_index += 1

            consumed_old = 0
            produced_new = 0

            while diff_index < len(diff_lines):

                line = diff_lines[diff_index]

                if line.startswith("@@"):
                    break

                if line == PatchApplier.NO_NEWLINE_MARKER:
                    raise ValueError("Unexpected newline marker.")

                if not line or line[0] not in " +-":
                    raise ValueError("Invalid diff line.")

                operation = line[0]
                content = line[1:]

                has_no_newline_marker = (
                    diff_index + 1 < len(diff_lines)
                    and diff_lines[diff_index + 1]
                    == PatchApplier.NO_NEWLINE_MARKER
                )

                if operation in " -":

                    if source_index >= len(source_lines):
                        raise ValueError(
                            "Patch references beyond source file."
                        )

                    actual_line = source_lines[source_index]
                    actual_content = actual_line.rstrip("\r\n")

                    if actual_content != content:
                        raise ValueError(
                            "Patch content does not match source."
                        )

                    if (
                        has_no_newline_marker
                        and actual_line.endswith(("\n", "\r"))
                    ):
                        raise ValueError(
                            "Newline marker does not match source file."
                        )

                    if operation == " ":
                        result.append(actual_line)
                        produced_new += 1

                    source_index += 1
                    consumed_old += 1

                elif operation == "+":

                    if has_no_newline_marker:
                        result.append(content)
                    else:
                        result.append(content + "\n")

                    produced_new += 1

                diff_index += 1

                if has_no_newline_marker:
                    diff_index += 1

            if consumed_old != old_count:
                raise ValueError(
                    "Old hunk line count does not match."
                )

            if produced_new != new_count:
                raise ValueError(
                    "New hunk line count does not match."
                )

            hunk_count += 1

        if hunk_count == 0:
            raise ValueError("Patch contains no valid hunks.")

        result.extend(source_lines[source_index:])

        return "".join(result)


if __name__ == "__main__":

    applier = PatchApplier()

    sample_diff = """--- a/sample.py
+++ b/sample.py
@@ -1,2 +1,2 @@
 def calculate(a, b):
-    return a - b
+    return a + b
"""

    with tempfile.TemporaryDirectory() as temp_dir:

        sample_file = Path(temp_dir) / "sample.py"

        sample_file.write_text(
            "def calculate(a, b):\n"
            "    return a - b\n",
            encoding="utf-8"
        )

        result = applier.apply_patch(
            sample_file,
            sample_diff
        )

        print("\n===== DEVPROOF AI PATCH APPLIER =====")
        print("Status:", result["status"])

        if result["status"] == "PATCH_APPLIED":

            print("\nPatched Code:")
            print(result["patched_code"])

            print(
                "Original modified:",
                result["original_modified"]
            )

        else:
            print("Message:", result["message"])