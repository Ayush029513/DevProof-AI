from core.test_context_analyzer import TestContextAnalyzer


def test_extracts_related_test_context(tmp_path):
    repository = tmp_path

    (repository / "sample_module.py").write_text(
        "def add(a, b):\n"
        "    return a + b\n",
        encoding="utf-8",
    )

    tests_dir = repository / "tests"
    tests_dir.mkdir()

    (tests_dir / "test_sample_module.py").write_text(
        "from sample_module import add\n\n"
        "def test_add():\n"
        "    assert add(2, 3) == 5\n",
        encoding="utf-8",
    )

    results = TestContextAnalyzer.extract_test_context(
        repository,
        repository / "sample_module.py",
    )

    assert len(results) == 1
    assert results[0]["test_name"] == "test_add"
    assert "assert add(2, 3) == 5" in results[0]["test_context"]


def test_ignores_unrelated_test_files(tmp_path):
    repository = tmp_path

    source_file = repository / "sample_module.py"
    source_file.write_text("def add(a, b):\n    return a + b\n")

    (repository / "test_other.py").write_text(
        "from other_module import something\n\n"
        "def test_something():\n"
        "    assert something()\n"
    )

    results = TestContextAnalyzer.extract_test_context(
        repository,
        source_file,
    )

    assert results == []


def test_ignores_invalid_python_test_files(tmp_path):
    repository = tmp_path

    source_file = repository / "sample_module.py"
    source_file.write_text("def add(a, b):\n    return a + b\n")

    (repository / "test_sample_module.py").write_text(
        "from sample_module import add\n"
        "def test_add(\n"
    )

    results = TestContextAnalyzer.extract_test_context(
        repository,
        source_file,
    )

    assert results == []


def test_returns_empty_for_missing_repository(tmp_path):
    results = TestContextAnalyzer.extract_test_context(
        tmp_path / "missing",
        tmp_path / "sample_module.py",
    )

    assert results == []


def test_rejects_source_file_outside_repository(tmp_path):
    repository = tmp_path / "repository"
    repository.mkdir()

    outside_file = tmp_path / "outside.py"
    outside_file.write_text("print('outside')\n")

    results = TestContextAnalyzer.extract_test_context(
        repository,
        outside_file,
    )

    assert results == []