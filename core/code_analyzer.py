import ast
from pathlib import Path


class PythonCodeAnalyzer:

    def analyze_file(self, file_path):

        path = Path(file_path)

        result = {
            "file": path.name,
            "functions": [],
            "classes": [],
            "imports": [],
            "syntax_error": None,
            "analysis_error": None
        }

        try:
            source_code = path.read_text(encoding="utf-8")

        except (OSError, UnicodeDecodeError) as error:
            result["analysis_error"] = str(error)
            return result

        try:
            tree = ast.parse(source_code)

            for node in ast.walk(tree):

                # Detect functions
                if isinstance(
                    node,
                    (ast.FunctionDef, ast.AsyncFunctionDef)
                ):
                    result["functions"].append(node.name)

                # Detect classes
                elif isinstance(node, ast.ClassDef):
                    result["classes"].append(node.name)

                # Detect imports
                elif isinstance(node, ast.Import):
                    for item in node.names:
                        result["imports"].append(item.name)

                elif isinstance(node, ast.ImportFrom):
                    result["imports"].append(node.module or "")

        except SyntaxError as error:
            result["syntax_error"] = str(error)

        return result


if __name__ == "__main__":

    analyzer = PythonCodeAnalyzer()

    report = analyzer.analyze_file(
        "core/repository_scanner.py"
    )

    print("\n===== DEVPROOF AI CODE ANALYSIS =====")

    print("File:", report["file"])

    print("\nClasses:")
    for item in report["classes"]:
        print("-", item)

    print("\nFunctions:")
    for item in report["functions"]:
        print("-", item)

    print("\nImports:")
    for item in report["imports"]:
        print("-", item)

    print("\nSyntax Errors:")
    print(report["syntax_error"] or "No syntax errors found!")

    print("\nAnalysis Errors:")
    print(report["analysis_error"] or "None")

    print("\nCode analysis completed!")