import ast
from pathlib import Path
from typing import ClassVar


class BugHunter:

    DANGEROUS_FUNCTIONS: ClassVar[dict[str, dict[str, str]]] = {
        "eval": {
            "severity": "HIGH",
            "description": "Dynamic code execution using eval()."
        },
        "exec": {
            "severity": "HIGH",
            "description": "Dynamic code execution using exec()."
        },
        "pickle.loads": {
            "severity": "HIGH",
            "description": "Unsafe deserialization using pickle.loads()."
        }
    }

    SECRET_KEYWORDS: ClassVar[set[str]] = {
        "password",
        "secret",
        "api_key",
        "apikey",
        "access_token",
        "auth_token"
    }

    def analyze_file(self, file_path):

        path = Path(file_path)

        if not path.exists() or not path.is_file():
            return {
                "status": "ERROR",
                "message": "File not found.",
                "findings": []
            }

        try:
            source_code = path.read_text(encoding="utf-8")
            tree = ast.parse(source_code)

        except (OSError, UnicodeDecodeError, SyntaxError) as error:
            return {
                "status": "ERROR",
                "message": str(error),
                "findings": []
            }

        lines = source_code.splitlines()
        findings = []

        for node in ast.walk(tree):

            if isinstance(node, ast.Call):

                function_name = self.get_function_name(node.func)

                # Detect dangerous functions
                if function_name in self.DANGEROUS_FUNCTIONS:

                    rule = self.DANGEROUS_FUNCTIONS[function_name]

                    self.add_finding(
                        findings,
                        node,
                        lines,
                        rule["severity"],
                        function_name,
                        rule["description"]
                    )

                # Detect subprocess shell=True
                if (
                    function_name.startswith("subprocess.")
                    and any(
                        keyword.arg == "shell"
                        and isinstance(keyword.value, ast.Constant)
                        and keyword.value.value is True
                        for keyword in node.keywords
                    )
                ):

                    self.add_finding(
                        findings,
                        node,
                        lines,
                        "HIGH",
                        "SHELL001",
                        "Subprocess command uses shell=True. "
                        "This may create command injection risks."
                    )

                # Detect disabled HTTPS verification
                if (
                    function_name.startswith("requests.")
                    and any(
                        keyword.arg == "verify"
                        and isinstance(keyword.value, ast.Constant)
                        and keyword.value.value is False
                        for keyword in node.keywords
                    )
                ):

                    self.add_finding(
                        findings,
                        node,
                        lines,
                        "MEDIUM",
                        "HTTP001",
                        "HTTPS certificate verification is disabled."
                    )

            # Detect potential hardcoded credentials
            elif isinstance(node, ast.Assign):

                for target in node.targets:

                    if isinstance(target, ast.Name):

                        variable_name = target.id.lower()

                        if (
                            any(
                                keyword in variable_name
                                for keyword in self.SECRET_KEYWORDS
                            )
                            and isinstance(node.value, ast.Constant)
                            and isinstance(node.value.value, str)
                            and node.value.value.strip()
                            and node.value.value.lower() not in {
                                "none",
                                "null",
                                "your_password",
                                "your_api_key",
                                "your_secret"
                            }
                        ):

                            self.add_finding(
                                findings,
                                node,
                                lines,
                                "HIGH",
                                "SECRET001",
                                "Potential hardcoded credential detected."
                            )

        return {
            "status": "COMPLETED",
            "file": path.name,
            "total_findings": len(findings),
            "findings": findings
        }

    @staticmethod
    def get_function_name(node):

        if isinstance(node, ast.Name):
            return node.id

        if isinstance(node, ast.Attribute):
            parent = BugHunter.get_function_name(node.value)
            return f"{parent}.{node.attr}"

        return ""

    @staticmethod
    def add_finding(
        findings,
        node,
        lines,
        severity,
        rule,
        description
    ):

        line_number = node.lineno

        findings.append({
            "rule": rule,
            "severity": severity,
            "line": line_number,
            "code": lines[line_number - 1].strip(),
            "description": description,
            "source": "AST_STATIC_ANALYSIS"
        })


if __name__ == "__main__":

    hunter = BugHunter()

    report = hunter.analyze_file("core/repository_scanner.py")

    print("\n===== DEVPROOF AI BUG HUNTER =====")

    print("File:", report.get("file"))
    print("Total findings:", report.get("total_findings"))

    for finding in report.get("findings", []):
        print("\nFinding:", finding["rule"])
        print("Severity:", finding["severity"])
        print("Line:", finding["line"])
        print("Code:", finding["code"])
        print("Description:", finding["description"])