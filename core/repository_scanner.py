import os
from pathlib import Path
from typing import ClassVar


class RepositoryScanner:

    SUPPORTED_EXTENSIONS: ClassVar[dict[str, str]] = {
        ".py": "Python",
        ".js": "JavaScript",
        ".ts": "TypeScript",
        ".java": "Java",
        ".cpp": "C++",
        ".c": "C",
        ".html": "HTML",
        ".css": "CSS",
        ".go": "Go",
        ".rs": "Rust"
    }

    IGNORE_DIRS: ClassVar[set[str]] = {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
        "dist",
        "build",
        "fixtures"
    }

    def __init__(self, repository_path):
        self.repository_path = Path(repository_path)

    def scan_repository(self):

        results = {
            "repository": self.repository_path.resolve().name,
            "total_files": 0,
            "languages": {},
            "files": []
        }

        for root, dirs, files in os.walk(self.repository_path):

            dirs[:] = [
                directory for directory in dirs
                if directory not in self.IGNORE_DIRS
            ]

            for file in files:

                file_path = Path(root) / file
                extension = file_path.suffix.lower()

                if extension in self.SUPPORTED_EXTENSIONS:

                    language = self.SUPPORTED_EXTENSIONS[extension]

                    results["total_files"] += 1

                    results["languages"][language] = (
                        results["languages"].get(language, 0) + 1
                    )

                    results["files"].append(str(file_path))

        return results


if __name__ == "__main__":

    scanner = RepositoryScanner(".")

    report = scanner.scan_repository()

    print("\n===== DEVPROOF AI REPOSITORY REPORT =====")

    print("Repository:", report["repository"])
    print("Total Source Files:", report["total_files"])

    print("\nLanguages:")

    for language, count in report["languages"].items():
        print(f"{language}: {count}")

    print("\nScan completed successfully!")