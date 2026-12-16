import json
import tomllib
from pathlib import Path


class DependencyAnalyzer:

    def __init__(self, repository_path="."):
        self.repository_path = Path(repository_path)

    def analyze_dependencies(self):

        result = {
            "python_dependencies": [],
            "javascript_dependencies": [],
            "files_found": []
        }

        # Analyze requirements.txt
        requirements_file = self.repository_path / "requirements.txt"

        if requirements_file.exists():

            result["files_found"].append("requirements.txt")

            for line in requirements_file.read_text(
                encoding="utf-8"
            ).splitlines():

                line = line.strip()

                if line and not line.startswith("#"):
                    result["python_dependencies"].append(line)

        # Analyze pyproject.toml
        pyproject_file = self.repository_path / "pyproject.toml"

        if pyproject_file.exists():

            result["files_found"].append("pyproject.toml")

            with open(pyproject_file, "rb") as file:
                data = tomllib.load(file)

            project = data.get("project", {})

            result["python_dependencies"].extend(
                project.get("dependencies", [])
            )

            optional = project.get("optional-dependencies", {})

            for dependencies in optional.values():
                result["python_dependencies"].extend(dependencies)

        # Analyze package.json
        package_file = self.repository_path / "package.json"

        if package_file.exists():

            result["files_found"].append("package.json")

            with open(package_file, "r", encoding="utf-8") as file:
                data = json.load(file)

            dependencies = data.get("dependencies", {})
            dev_dependencies = data.get("devDependencies", {})

            result["javascript_dependencies"] = [
                f"{name}: {version}"
                for name, version in {
                    **dependencies,
                    **dev_dependencies
                }.items()
            ]

        # Remove duplicate dependencies
        result["python_dependencies"] = list(
            dict.fromkeys(result["python_dependencies"])
        )

        return result


if __name__ == "__main__":

    analyzer = DependencyAnalyzer(".")

    report = analyzer.analyze_dependencies()

    print("\n===== DEVPROOF AI DEPENDENCY REPORT =====")

    print("\nManifest Files Found:")

    for file in report["files_found"]:
        print("-", file)

    print("\nPython Dependencies:")

    for dependency in report["python_dependencies"]:
        print("-", dependency)

    print("\nJavaScript Dependencies:")

    for dependency in report["javascript_dependencies"]:
        print("-", dependency)

    print("\nDependency analysis completed!")