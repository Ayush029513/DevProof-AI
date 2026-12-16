from agents.regression_tester import RegressionTester


def create_test_repository(tmp_path):
    repository = tmp_path / "sample_project"
    repository.mkdir()

    source_file = repository / "calculator.py"
    source_file.write_text(
        "def add(a, b):\n"
        "    return a - b\n",
        encoding="utf-8"
    )

    test_file = repository / "test_calculator.py"
    test_file.write_text(
        "from calculator import add\n\n"
        "def test_add():\n"
        "    assert add(2, 3) == 5\n\n"
        "def test_add_another():\n"
        "    assert add(1, 1) == 2\n",
        encoding="utf-8"
    )

    return repository, source_file


def test_targeted_tests_detect_corrected_code(tmp_path):
    repository, _ = create_test_repository(tmp_path)

    corrected_code = (
        "def add(a, b):\n"
        "    return a + b\n"
    )

    tester = RegressionTester()

    result = tester.run_targeted_tests(
        repository,
        "calculator.py",
        corrected_code,
        [
            {
                "test_file": "test_calculator.py",
                "test_name": "test_add"
            }
        ]
    )

    assert result["status"] == "PASSED"
    assert result["passed"] is True
    assert result["targeted"] is True


def test_targeted_tests_detect_incorrect_code(tmp_path):
    repository, _ = create_test_repository(tmp_path)

    incorrect_code = (
        "def add(a, b):\n"
        "    return a - b\n"
    )

    tester = RegressionTester()

    result = tester.run_targeted_tests(
        repository,
        "calculator.py",
        incorrect_code,
        [
            {
                "test_file": "test_calculator.py",
                "test_name": "test_add"
            }
        ]
    )

    assert result["status"] == "FAILED"
    assert result["passed"] is False


def test_targeted_tests_preserve_original_file(tmp_path):
    repository, source_file = create_test_repository(tmp_path)

    original_code = source_file.read_text(encoding="utf-8")

    corrected_code = (
        "def add(a, b):\n"
        "    return a + b\n"
    )

    tester = RegressionTester()

    tester.run_targeted_tests(
        repository,
        "calculator.py",
        corrected_code,
        [
            {
                "test_file": "test_calculator.py",
                "test_name": "test_add"
            }
        ]
    )

    assert source_file.read_text(encoding="utf-8") == original_code


def test_targeted_tests_reject_invalid_test_path(tmp_path):
    repository, _ = create_test_repository(tmp_path)

    tester = RegressionTester()

    result = tester.run_targeted_tests(
        repository,
        "calculator.py",
        "def add(a, b):\n    return a + b\n",
        [
            {
                "test_file": "../outside.py",
                "test_name": "test_add"
            }
        ]
    )

    assert result["status"] == "ERROR"
    assert result["passed"] is False