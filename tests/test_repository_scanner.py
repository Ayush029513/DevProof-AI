import tempfile
from pathlib import Path

from core.repository_scanner import RepositoryScanner


def test_scanner_detects_python_files():

    with tempfile.TemporaryDirectory() as temp_dir:

        project = Path(temp_dir)

        (project / "main.py").write_text(
            "print('Hello World')",
            encoding="utf-8"
        )

        (project / "app.js").write_text(
            "console.log('Hello')",
            encoding="utf-8"
        )

        scanner = RepositoryScanner(project)

        report = scanner.scan_repository()

        assert report["total_files"] == 2
        assert report["languages"]["Python"] == 1
        assert report["languages"]["JavaScript"] == 1


def test_scanner_ignores_venv():

    with tempfile.TemporaryDirectory() as temp_dir:

        project = Path(temp_dir)

        venv = project / ".venv"
        venv.mkdir()

        (venv / "ignored.py").write_text(
            "print('Ignore')",
            encoding="utf-8"
        )

        scanner = RepositoryScanner(project)

        report = scanner.scan_repository()

        assert report["total_files"] == 0