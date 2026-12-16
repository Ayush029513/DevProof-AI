import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from config.llm import get_llm


class AICodeReviewer:

    def __init__(self):
        self.llm = get_llm()

    def review_file(self, file_path):

        path = Path(file_path)

        if not path.exists():
            return "ERROR: File not found."

        if not path.is_file():
            return "ERROR: The provided path is not a file."

        try:
            source_code = path.read_text(encoding="utf-8")

        except (OSError, UnicodeDecodeError) as error:
            return f"ERROR: Unable to read file: {error}"

        numbered_code = "\n".join(
            f"{number}: {line}"
            for number, line in enumerate(
                source_code.splitlines(),
                start=1
            )
        )

        prompt = f"""
You are a senior Python software engineer and code reviewer.

Your task is to identify genuine bugs and security problems.

STRICT REVIEW RULES:

1. Report only demonstrable problems.
2. Never invent bugs or security vulnerabilities.
3. Do not confuse code improvements with actual bugs.
4. Every finding must contain an exact source line number.
5. The code snippet must match the original source exactly.
6. Explain why the code causes a problem.
7. Suggest a practical fix.
8. Do not repeat findings.
9. Do not invent repository statistics.
10. If no genuine issues exist, write:
    No confirmed issues found.

For every finding, use this format:

Finding:
Type:
Line:
Code:
Problem:
Explanation:
Suggested Fix:
Confidence: High / Medium / Low

Only report findings supported by the supplied source code.

SOURCE CODE:

{numbered_code}
"""

        try:
            response = self.llm.invoke(prompt)
            return response.content

        except Exception as error:  # noqa: BLE001
            return f"AI REVIEW ERROR: {error}"