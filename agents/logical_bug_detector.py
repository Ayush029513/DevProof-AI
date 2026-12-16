import ast
from pathlib import Path


class LogicalBugDetector(ast.NodeVisitor):

    def __init__(self):
        self.findings = []
        self.source_code = ""
        self.function_stack = []

    def get_confidence(self, rule):

        confidence_levels = {
            "CONSTANT_CONDITION": "HIGH",
            "SELF_COMPARISON": "MEDIUM",
            "DUPLICATE_BOOLEAN_EXPRESSION": "LOW",
            "SUSPICIOUS_IDENTITY_COMPARISON": "HIGH",
            "RETURN_IN_FINALLY": "HIGH",
            "IDENTICAL_BRANCH_RETURNS": "MEDIUM"
        }

        return confidence_levels.get(rule, "LOW")

    def get_function_context(self, node):

        if not self.function_stack:
            return {
                "function_name": None,
                "parameters": [],
                "function_context": ast.get_source_segment(
                    self.source_code,
                    node
                ) or ""
            }

        function = self.function_stack[-1]

        parameters = [
            argument.arg
            for argument in function.args.args
        ]

        return {
            "function_name": function.name,
            "parameters": parameters,
            "function_context": ast.get_source_segment(
                self.source_code,
                function
            ) or ""
        }

    def add_finding(
        self,
        node,
        rule,
        severity,
        message,
        evidence
    ):

        context = self.get_function_context(node)

        self.findings.append({
            "rule": rule,
            "severity": severity,
            "line": node.lineno,
            "message": message,
            "evidence": evidence,
            "confidence": self.get_confidence(rule),
            **context
        })

    def visit_FunctionDef(self, node):

        self.function_stack.append(node)

        self.generic_visit(node)

        self.function_stack.pop()

    def visit_AsyncFunctionDef(self, node):

        self.function_stack.append(node)

        self.generic_visit(node)

        self.function_stack.pop()

    def visit_If(self, node):

        # Detect conditions that are always True or False.
        if (
            isinstance(node.test, ast.Constant)
            and isinstance(node.test.value, bool)
        ):
            self.add_finding(
                node,
                "CONSTANT_CONDITION",
                "MEDIUM",
                "Conditional branch has a constant condition.",
                ast.unparse(node.test)
            )

        # Detect comparisons such as x == x or x != x.
        if isinstance(node.test, ast.Compare):

            left = node.test.left

            for operator, comparator in zip(
                node.test.ops,
                node.test.comparators
            ):

                if (
                    ast.dump(left) == ast.dump(comparator)
                    and isinstance(
                        operator,
                        (ast.Eq, ast.NotEq)
                    )
                ):
                    self.add_finding(
                        node,
                        "SELF_COMPARISON",
                        "MEDIUM",
                        "A value is being compared with itself. Inspect the function parameters and surrounding logic before proposing a correction.",
                        ast.unparse(node.test)
                    )

                left = comparator

        # Detect identical return values in both branches.
        if len(node.body) == 1 and len(node.orelse) == 1:

            body_statement = node.body[0]
            else_statement = node.orelse[0]

            if (
                isinstance(body_statement, ast.Return)
                and isinstance(else_statement, ast.Return)
                and body_statement.value is not None
                and else_statement.value is not None
                and ast.dump(body_statement.value)
                == ast.dump(else_statement.value)
            ):
                self.add_finding(
                    node,
                    "IDENTICAL_BRANCH_RETURNS",
                    "MEDIUM",
                    "Both branches return the same value. Inspect the condition and function context to determine whether this is intentional.",
                    ast.unparse(node)
                )

        self.generic_visit(node)

    def visit_BoolOp(self, node):

        # Detect repeated expressions in AND/OR conditions.
        expressions = [
            ast.dump(value)
            for value in node.values
        ]

        if len(expressions) != len(set(expressions)):
            self.add_finding(
                node,
                "DUPLICATE_BOOLEAN_EXPRESSION",
                "LOW",
                "The same expression appears multiple times.",
                ast.unparse(node)
            )

        self.generic_visit(node)

    def visit_Compare(self, node):

        # Detect incorrect identity comparisons with literals.
        for operator, comparator in zip(
            node.ops,
            node.comparators
        ):

            if isinstance(operator, (ast.Is, ast.IsNot)):

                allowed_constants = (
                    type(None),
                    bool
                )

                if (
                    isinstance(comparator, ast.Constant)
                    and not isinstance(
                        comparator.value,
                        allowed_constants
                    )
                ):
                    self.add_finding(
                        node,
                        "SUSPICIOUS_IDENTITY_COMPARISON",
                        "MEDIUM",
                        "Identity comparison with a non-singleton literal.",
                        ast.unparse(node)
                    )

        self.generic_visit(node)

    def visit_Try(self, node):

        # Detect returns inside finally blocks.
        for statement in node.finalbody:

            for child in ast.walk(statement):

                if isinstance(child, ast.Return):
                    self.add_finding(
                        child,
                        "RETURN_IN_FINALLY",
                        "HIGH",
                        "Return inside finally may override an earlier return or suppress an exception.",
                        ast.unparse(child)
                    )

        self.generic_visit(node)

    def analyze_file(self, file_path):

        path = Path(file_path)

        if not path.exists() or not path.is_file():
            return {
                "status": "ERROR",
                "message": "File not found.",
                "findings": []
            }

        try:
            self.source_code = path.read_text(
                encoding="utf-8"
            )

            tree = ast.parse(self.source_code)

        except (OSError, UnicodeDecodeError, SyntaxError) as error:
            return {
                "status": "ERROR",
                "message": str(error),
                "findings": []
            }

        self.findings = []
        self.function_stack = []

        self.visit(tree)

        return {
            "status": "SUCCESS",
            "file": str(path),
            "total_findings": len(self.findings),
            "findings": self.findings
        }


if __name__ == "__main__":

    detector = LogicalBugDetector()

    result = detector.analyze_file(
        "tests/fixtures/sample.py"
    )

    print("\n===== DEVPROOF AI LOGICAL BUG DETECTOR =====")
    print("Status:", result["status"])
    print("Findings:", result["total_findings"])

    for finding in result["findings"]:
        print("\nRule:", finding["rule"])
        print("Severity:", finding["severity"])
        print("Confidence:", finding["confidence"])
        print("Line:", finding["line"])
        print("Function:", finding.get("function_name"))
        print("Parameters:", finding.get("parameters"))
        print("Message:", finding["message"])
        print("Evidence:", finding["evidence"])
        print("Function context:")
        print(finding["function_context"])