import json
import subprocess
import sys
from pathlib import Path


class StaticAnalyzer:

    def analyze_file(self, file_path):

        path = Path(file_path)

        if not path.exists() or not path.is_file():
            return {
                "file": path.name,
                "error": "File not found"
            }

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "ruff",
                "check",
                str(path),
                "--output-format",
                "json"
            ],
            capture_output=True,
            text=True,
            check=False
        )

        try:
            findings = json.loads(result.stdout)

        except json.JSONDecodeError:
            return {
                "file": path.name,
                "error": result.stderr or "Unable to parse Ruff output",
                "return_code": result.returncode
            }

        return {
            "file": path.name,
            "total_issues": len(findings),
            "issues": findings
        }