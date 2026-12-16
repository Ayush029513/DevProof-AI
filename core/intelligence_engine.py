import json
from pathlib import Path

from code_analyzer import PythonCodeAnalyzer
from dependency_analyzer import DependencyAnalyzer
from repository_scanner import RepositoryScanner


class RepositoryIntelligenceEngine:

    def __init__(self, repository_path="."):
        self.repository_path = Path(repository_path)

        self.scanner = RepositoryScanner(self.repository_path)
        self.code_analyzer = PythonCodeAnalyzer()
        self.dependency_analyzer = DependencyAnalyzer(
            self.repository_path
        )

    def analyze_repository(self):

        print("\n[1/3] Scanning repository...")

        scan_report = self.scanner.scan_repository()

        print("[2/3] Analyzing Python code...")

        code_reports = []

        for file_path in scan_report["files"]:

            if file_path.endswith(".py"):

                report = self.code_analyzer.analyze_file(file_path)
                code_reports.append(report)

        print("[3/3] Analyzing dependencies...")

        dependency_report = (
            self.dependency_analyzer.analyze_dependencies()
        )

        final_report = {
            "repository": scan_report["repository"],
            "total_source_files": scan_report["total_files"],
            "languages": scan_report["languages"],
            "code_analysis": code_reports,
            "dependencies": dependency_report
        }

        return final_report


if __name__ == "__main__":

    engine = RepositoryIntelligenceEngine(".")

    report = engine.analyze_repository()

    print("\n===== DEVPROOF AI INTELLIGENCE REPORT =====")

    print(json.dumps(report, indent=4))

    output_file = Path("results")
    output_file.mkdir(exist_ok=True)

    with open(
        output_file / "repository_report.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(report, file, indent=4)

    print("\nReport saved to results/repository_report.json")
    print("Repository analysis completed successfully!")