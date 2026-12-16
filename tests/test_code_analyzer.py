import tempfile
from pathlib import Path

from core.code_analyzer import PythonCodeAnalyzer


def test_analyzer_detects_functions_and_classes():

    code = """
class Student:

    def study(self):
        return "Learning AI"


def hello():
    return "Hello"
"""

    with tempfile.TemporaryDirectory() as temp_dir:

        file_path = Path(temp_dir) / "sample.py"
        file_path.write_text(code, encoding="utf-8")

        analyzer = PythonCodeAnalyzer()

        report = analyzer.analyze_file(file_path)

        assert "Student" in report["classes"]
        assert "study" in report["functions"]
        assert "hello" in report["functions"]
        assert report["syntax_error"] is None


def test_analyzer_detects_syntax_error():

    with tempfile.TemporaryDirectory() as temp_dir:

        file_path = Path(temp_dir) / "broken.py"

        file_path.write_text(
            "def hello(\n",
            encoding="utf-8"
        )

        analyzer = PythonCodeAnalyzer()

        report = analyzer.analyze_file(file_path)

        assert report["syntax_error"] is not None