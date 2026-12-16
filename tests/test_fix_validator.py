import pytest

from agents.fix_validator import FixValidator


@pytest.fixture
def validator():
    return FixValidator()


@pytest.fixture
def source_file(tmp_path):
    file_path = tmp_path / "sample.py"

    file_path.write_text(
        "def calculate(a, b):\n"
        "    return a - b\n",
        encoding="utf-8"
    )

    return file_path


def create_valid_diff():
    return """--- a/sample.py
+++ b/sample.py
@@ -1,2 +1,2 @@
 def calculate(a, b):
-    return a - b
+    return a + b
"""


@pytest.mark.parametrize("diff_key", ["diff", "proposed_diff"])
def test_accepts_both_diff_formats(
    validator,
    source_file,
    diff_key
):
    response = {
        "status": "PROPOSAL_GENERATED",
        diff_key: create_valid_diff()
    }

    result = validator.validate_fix(source_file, response)

    assert result["status"] == "VALIDATION_PASSED"
    assert result["syntax_valid"] is True
    assert result["ruff_issues"] == 0
    assert result["original_modified"] is False


def test_original_file_remains_unchanged(
    validator,
    source_file
):
    original_code = source_file.read_text(encoding="utf-8")

    response = {
        "status": "PROPOSAL_GENERATED",
        "diff": create_valid_diff()
    }

    validator.validate_fix(source_file, response)

    assert source_file.read_text(encoding="utf-8") == original_code


def test_rejects_missing_diff(
    validator,
    source_file
):
    response = {
        "status": "PROPOSAL_GENERATED"
    }

    result = validator.validate_fix(source_file, response)

    assert result["status"] == "REJECTED"
    assert result["original_modified"] is False


def test_rejects_invalid_developer_response(
    validator,
    source_file
):
    result = validator.validate_fix(
        source_file,
        "invalid response"
    )

    assert result["status"] == "REJECTED"
    assert result["original_modified"] is False


def test_rejects_invalid_proposal_status(
    validator,
    source_file
):
    response = {
        "status": "INVALID_DIFF",
        "diff": create_valid_diff()
    }

    result = validator.validate_fix(source_file, response)

    assert result["status"] == "REJECTED"
    assert result["original_modified"] is False