import ast
import re
from pathlib import Path


class FindingVerifier:

    def verify_file(self, file_path, ai_review):

        path = Path(file_path)

        if not path.exists() or not path.is_file():
            return {
                "status": "ERROR",
                "message": "Source file not found."
            }

        try:
            source_code = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            return {
                "status": "ERROR",
                "message": f"Unable to read source file: {error}"
            }

        lines = source_code.splitlines()

        try:
            tree = ast.parse(source_code)
        except SyntaxError as error:
            return {
                "status": "ERROR",
                "message": f"Source syntax error: {error}"
            }

        functions = {
            node.name
            for node in ast.walk(tree)
            if isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef)
            )
        }

        classes = {
            node.name
            for node in ast.walk(tree)
            if isinstance(node, ast.ClassDef)
        }

        findings = []
        seen_findings = set()

        # Handle empty or error responses.
        if not isinstance(ai_review, str):
            ai_review = str(ai_review)

        if "AI REVIEW ERROR:" in ai_review:
            return {
                "status": "AI_REVIEW_ERROR",
                "file": path.name,
                "message": ai_review,
                "findings": [],
                "verification_completed": False
            }

        if "No confirmed issues found." in ai_review:
            return {
                "status": "COMPLETED",
                "file": path.name,
                "total_lines": len(lines),
                "classes_found": sorted(classes),
                "functions_found": sorted(functions),
                "findings": [],
                "total_findings": 0,
                "verification_completed": True
            }

        # Extract structured finding blocks.
        finding_blocks = re.split(
            r"(?im)^\s*Finding\s*:",
            ai_review
        )[1:]

        for block in finding_blocks:

            line_match = re.search(
                r"(?im)^\s*Line\s*:\s*(\d+)",
                block
            )

            code_match = re.search(
                r"(?im)^\s*Code\s*:\s*(.+)",
                block
            )

            problem_match = re.search(
                r"(?im)^\s*Problem\s*:\s*(.+)",
                block
            )

            if not line_match:
                findings.append({
                    "status": "INSUFFICIENT_EVIDENCE",
                    "message": "Finding does not contain a valid line number."
                })
                continue

            line_number = int(line_match.group(1))

            if not 1 <= line_number <= len(lines):
                findings.append({
                    "line": line_number,
                    "status": "INVALID_REFERENCE",
                    "message": "Referenced line does not exist."
                })
                continue

            if not code_match or not problem_match:
                findings.append({
                    "line": line_number,
                    "status": "INSUFFICIENT_EVIDENCE",
                    "message": "Missing code snippet or problem description."
                })
                continue

            reported_code = code_match.group(1).strip()
            actual_code = lines[line_number - 1].strip()

            # Check whether the AI quoted the actual source line.
            if reported_code != actual_code:
                findings.append({
                    "line": line_number,
                    "status": "CODE_MISMATCH",
                    "reported_code": reported_code,
                    "actual_code": actual_code,
                    "message": "Reported code does not match source code."
                })
                continue

            # Detect duplicate findings.
            problem = problem_match.group(1).strip()

            finding_key = (
                line_number,
                reported_code,
                problem.lower()
            )

            if finding_key in seen_findings:
                findings.append({
                    "line": line_number,
                    "status": "DUPLICATE",
                    "message": "Duplicate finding detected."
                })
                continue

            seen_findings.add(finding_key)

            findings.append({
                "line": line_number,
                "status": "REFERENCE_AND_CODE_VERIFIED",
                "code": actual_code,
                "problem": problem,
                "message": "Line number and code snippet match."
            })

        verified_count = sum(
            finding["status"] == "REFERENCE_AND_CODE_VERIFIED"
            for finding in findings
        )

        return {
            "status": "COMPLETED",
            "file": path.name,
            "total_lines": len(lines),
            "classes_found": sorted(classes),
            "functions_found": sorted(functions),
            "findings": findings,
            "total_findings": len(findings),
            "verified_findings": verified_count,
            "verification_completed": True
        }


if __name__ == "__main__":

    verifier = FindingVerifier()

    sample_review = """
Finding:
Type: Bug
Line: 25
Code: "dist",
Problem: Example finding for verification.
"""

    report = verifier.verify_file(
        "core/repository_scanner.py",
        sample_review
    )

    print("\n===== DEVPROOF AI FINDING VERIFICATION =====")
    print(report)