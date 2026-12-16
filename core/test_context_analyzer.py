import ast
from pathlib import Path
from typing import ClassVar


class TestContextAnalyzer:

    IGNORED_DIRECTORIES: ClassVar[frozenset[str]] = frozenset({
        ".venv",
        "venv",
        "__pycache__",
        ".git",
        "node_modules",
        "dist",
        "build",
    })

    @staticmethod
    def extract_test_context(repository_path, source_file):

        try:
            repository = Path(repository_path).resolve()
            target_file = Path(source_file).resolve()
        except (OSError, RuntimeError, TypeError, ValueError):
            return []

        if not repository.is_dir():
            return []

        if not target_file.is_file():
            return []

        try:
            target_file.relative_to(repository)
        except ValueError:
            return []

        test_files = set(repository.rglob("test_*.py"))
        test_files.update(repository.rglob("*_test.py"))

        contexts = []
        target_module = target_file.stem

        for test_file in sorted(test_files):

            if any(
                part in TestContextAnalyzer.IGNORED_DIRECTORIES
                for part in test_file.parts
            ):
                continue

            try:
                resolved_test = test_file.resolve()
                resolved_test.relative_to(repository)

                source = resolved_test.read_text(encoding="utf-8")
                tree = ast.parse(source)

            except (
                OSError,
                UnicodeDecodeError,
                SyntaxError,
                RuntimeError,
                ValueError,
            ):
                continue

            imported_modules = set()
            imported_names = set()

            for child in tree.body:

                if isinstance(child, ast.Import):
                    for alias in child.names:
                        imported_modules.add(
                            alias.name.split(".")[0]
                        )

                elif (
                    isinstance(child, ast.ImportFrom)
                    and child.module
                ):
                    imported_modules.add(
                        child.module.split(".")[0]
                    )

                    for alias in child.names:
                        imported_names.add(alias.name)

            if target_module not in imported_modules:
                continue

            for node in ast.walk(tree):

                if not isinstance(
                    node,
                    (ast.FunctionDef, ast.AsyncFunctionDef)
                ):
                    continue

                if not node.name.startswith("test_"):
                    continue

                test_context = ast.get_source_segment(
                    source,
                    node
                )

                if not test_context:
                    continue

                contexts.append({
                    "test_file": str(
                        resolved_test.relative_to(repository)
                    ),
                    "test_name": node.name,
                    "test_context": test_context,
                    "imported_modules": sorted(imported_modules),
                    "imported_names": sorted(imported_names),
                })

        return contexts
