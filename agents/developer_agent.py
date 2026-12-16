import ast
import difflib
import json
import re
from pathlib import Path

from config.llm import get_llm


class DeveloperAgent:

    def __init__(self):
        self.llm = get_llm()

    @staticmethod
    def extract_json(content):
        if not isinstance(content, str):
            raise TypeError("AI response must be a string.")

        content = content.strip()

        if not content:
            raise ValueError("AI returned an empty response.")

        content = re.sub(
            r"^```(?:json)?\s*",
            "",
            content,
            flags=re.IGNORECASE,
        )

        content = re.sub(r"\s*```$", "", content).strip()

        try:
            result = json.loads(content)
        except json.JSONDecodeError:
            result = None

        if isinstance(result, dict):
            return result

        if isinstance(result, list):
            for item in result:
                if (
                    isinstance(item, dict)
                    and item.get("status") in {
                        "FIX_PROPOSED",
                        "NO_SAFE_FIX",
                    }
                ):
                    return item

        decoder = json.JSONDecoder()

        for index, character in enumerate(content):
            if character != "{":
                continue

            try:
                result, _ = decoder.raw_decode(content[index:])
            except json.JSONDecodeError:
                continue

            if isinstance(result, dict):
                return result

        json.loads(content)

        raise TypeError(
            "AI response must contain a valid JSON object."
        )

    @staticmethod
    def is_test_file(file_path):
        name = Path(file_path).name.lower()

        return (
            name.startswith("test_")
            or name.endswith("_test.py")
        )

    @staticmethod
    def extract_test_assertions(test_context):
        """Extract assertions and the functions they exercise."""

        results = []

        if not isinstance(test_context, list):
            return results

        for item in test_context:
            if not isinstance(item, dict):
                continue

            source = item.get("test_context")

            if not isinstance(source, str):
                continue

            try:
                tree = ast.parse(source)
            except SyntaxError:
                continue

            for node in ast.walk(tree):
                if not isinstance(
                    node,
                    (ast.FunctionDef, ast.AsyncFunctionDef),
                ):
                    continue

                if not node.name.startswith("test_"):
                    continue

                assertions = []

                for child in ast.walk(node):
                    if not isinstance(child, ast.Assert):
                        continue

                    assertion = ast.get_source_segment(
                        source,
                        child,
                    )

                    if not assertion:
                        continue

                    functions_tested = [
                        call.func.id
                        for call in ast.walk(child)
                        if isinstance(call, ast.Call)
                        and isinstance(call.func, ast.Name)
                    ]

                    assertions.append({
                        "assertion": assertion,
                        "functions_tested": functions_tested,
                    })

                if assertions:
                    results.append({
                        "test_name": node.name,
                        "assertions": assertions,
                    })

        return results

    @staticmethod
    def validate_diff(proposed_diff, file_path, source_code):
        """Validate unified diff headers and original source context."""

        if not all(
            isinstance(value, str)
            for value in (proposed_diff, file_path, source_code)
        ):
            return False

        lines = proposed_diff.splitlines()

        if len(lines) < 4:
            return False

        normalized_path = Path(file_path).as_posix()

        if lines[0] != f"--- a/{normalized_path}":
            return False

        if lines[1] != f"+++ b/{normalized_path}":
            return False

        source_lines = source_code.splitlines()
        reconstructed = []
        source_position = 0
        index = 2
        changed = False
        hunk_found = False

        hunk_pattern = re.compile(
            r"^@@ -(\d+)(?:,(\d+))? "
            r"\+(\d+)(?:,(\d+))? @@(?:.*)$"
        )

        while index < len(lines):
            match = hunk_pattern.match(lines[index])

            if not match:
                return False

            hunk_found = True

            old_start = int(match.group(1))
            old_count = int(match.group(2) or 1)
            new_count = int(match.group(4) or 1)

            if old_start < 1:
                return False

            target_position = old_start - 1

            if target_position < source_position:
                return False

            reconstructed.extend(
                source_lines[source_position:target_position]
            )

            source_position = target_position

            index += 1
            old_chunk = []
            actual_old_count = 0
            actual_new_count = 0

            while (
                index < len(lines)
                and not lines[index].startswith("@@")
            ):
                line = lines[index]

                if line.startswith("\\"):
                    index += 1
                    continue

                if not line or line[0] not in " +-":
                    return False

                content = line[1:]

                if line[0] in (" ", "-"):
                    old_chunk.append(content)
                    actual_old_count += 1

                if line[0] in (" ", "+"):
                    actual_new_count += 1

                if line[0] in (" ", "-"):
                    reconstructed.append(content)

                if line[0] == "+":
                    reconstructed.append(content)
                    changed = True

                index += 1

            if actual_old_count != old_count:
                return False

            if actual_new_count != new_count:
                return False

            if source_lines[
                source_position:source_position + old_count
            ] != old_chunk:
                return False

            source_position += old_count

        reconstructed.extend(source_lines[source_position:])

        return (
            hunk_found
            and changed
            and reconstructed != source_lines
        )

    @staticmethod
    def create_diff(file_path, original_code, proposed_code):
        """Generate a unified diff locally."""

        if not all(
            isinstance(value, str)
            for value in (original_code, proposed_code)
        ):
            return ""

        diff = difflib.unified_diff(
            original_code.splitlines(keepends=True),
            proposed_code.splitlines(keepends=True),
            fromfile=f"a/{Path(file_path).as_posix()}",
            tofile=f"b/{Path(file_path).as_posix()}",
        )

        return "".join(diff)

    @staticmethod
    def extract_relevant_tests(test_context):
        """Return valid test contexts."""

        if not isinstance(test_context, list):
            return []

        relevant_tests = []

        for item in test_context:
            if not isinstance(item, dict):
                continue

            test_name = item.get("test_name", "unknown_test")
            source = item.get("test_context")

            if not isinstance(source, str):
                continue

            try:
                ast.parse(source)
            except SyntaxError:
                continue

            relevant_tests.append({
                "test_name": test_name,
                "test_context": source,
            })

        return relevant_tests

    def build_prompt(
        self,
        file_path,
        source_code,
        issues,
        test_context=None,
    ):
        """Build a test-driven repair prompt."""

        assertions = self.extract_test_assertions(
            test_context or []
        )

        prompt = f"""
You are a careful senior Python developer.

Your task is to propose a minimal and safe correction.

FILE:
{file_path}

ORIGINAL SOURCE CODE:
{source_code}

REPORTED ISSUES:
{json.dumps(issues, indent=2, default=str)}

RELATED TEST CONTEXT:
{json.dumps(test_context or [], indent=2, default=str)}

EXTRACTED TEST ASSERTIONS:
{json.dumps(assertions, indent=2, default=str)}

STRICT RULES:
1. Understand the original code before proposing a fix.
2. Fix only issues supported by the supplied evidence.
3. Preserve existing behavior unless it is demonstrably incorrect.
4. Do not remove unrelated functionality.
5. Do not invent requirements.
6. Do not modify tests.
7. Return the COMPLETE corrected Python source code.
8. Do not return a unified diff.
9. Do not use placeholders or omit parts of the source.
10. If a safe correction cannot be determined, return NO_SAFE_FIX.

Return only valid JSON.

For a safe fix:
{{
    "status": "FIX_PROPOSED",
    "explanation": "Explain the correction briefly.",
    "proposed_code": "Complete corrected Python source code"
}}

If no safe fix is possible:
{{
    "status": "NO_SAFE_FIX",
    "explanation": "Explain why a safe correction cannot be determined."
}}
"""
        return prompt

    def propose_fix(
        self,
        file_path,
        issues,
        test_context=None,
    ):
        """Generate a proposed fix without modifying the original file."""

        path = Path(file_path)

        if not path.is_file():
            return {
                "status": "ERROR",
                "file": str(path),
                "message": "Source file does not exist.",
                "source_modified": False,
            }

        if self.is_test_file(path):
            return {
                "status": "SKIPPED",
                "file": str(path),
                "message": "Test files are not modified by DeveloperAgent.",
                "source_modified": False,
            }

        if not issues:
            return {
                "status": "SKIPPED",
                "file": str(path),
                "message": "No issues were provided.",
                "source_modified": False,
            }

        try:
            original_code = path.read_text(encoding="utf-8")
            ast.parse(original_code)

        except (OSError, UnicodeError, SyntaxError) as error:
            return {
                "status": "ERROR",
                "file": str(path),
                "message": f"Could not read or parse original source: {error}",
                "source_modified": False,
            }

        try:
            prompt = self.build_prompt(
                file_path=str(path),
                source_code=original_code,
                issues=issues,
                test_context=test_context,
            )

            response = self.llm.invoke(prompt)

            content = (
                response.content
                if hasattr(response, "content")
                else str(response)
            )

            result = self.extract_json(content)

        except (ValueError, TypeError, RuntimeError, OSError) as error:
            return {
                "status": "ERROR",
                "file": str(path),
                "message": f"AI request failed: {error}",
                "source_modified": False,
            }

        status = result.get("status")

        if status == "NO_SAFE_FIX":
            return {
                "status": "NO_SAFE_FIX",
                "file": str(path),
                "explanation": result.get(
                    "explanation",
                    "AI could not determine a safe correction.",
                ),
                "proposed_diff": None,
                "source_modified": False,
            }

        if status != "FIX_PROPOSED":
            return {
                "status": "REJECTED",
                "file": str(path),
                "message": "AI did not return a valid fix proposal.",
                "source_modified": False,
            }

        proposed_code = result.get("proposed_code")

        if (
            not isinstance(proposed_code, str)
            or not proposed_code.strip()
        ):
            return {
                "status": "REJECTED",
                "file": str(path),
                "message": "AI did not provide complete proposed source code.",
                "source_modified": False,
            }

        try:
            ast.parse(proposed_code)
        except SyntaxError as error:
            return {
                "status": "REJECTED",
                "file": str(path),
                "message": f"Proposed source contains a syntax error: {error}",
                "source_modified": False,
            }

        proposed_diff = self.create_diff(
            path,
            original_code,
            proposed_code,
        )

        if not proposed_diff:
            return {
                "status": "NO_SAFE_FIX",
                "file": str(path),
                "message": "The proposed source contains no changes.",
                "source_modified": False,
            }

        if not self.validate_diff(
            proposed_diff,
            str(path),
            original_code,
        ):
            return {
                "status": "INVALID_DIFF",
                "file": str(path),
                "message": "Generated diff failed validation.",
                "proposed_diff": None,
                "source_modified": False,
            }

        return {
            "status": "PROPOSAL_GENERATED",
            "file": str(path),
            "explanation": result.get(
                "explanation",
                "A proposed correction was generated.",
            ),
            "proposed_diff": proposed_diff,
            "proposed_code": proposed_code,
            "source_modified": False,
        }