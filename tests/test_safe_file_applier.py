import hashlib
from pathlib import Path

from agents.safe_file_applier import SafeFileApplier


def generate_hash(code):
    return hashlib.sha256(
        code.encode("utf-8")
    ).hexdigest()


def create_reports(original_code, corrected_code):

    validation_report = {
        "status": "VALIDATION_PASSED",
        "corrected_code": corrected_code
    }

    regression_report = {
        "status": "PASSED"
    }

    approval_report = {
        "status": "APPROVED",
        "approved": True,
        "original_sha256": generate_hash(original_code),
        "corrected_sha256": generate_hash(corrected_code)
    }

    return validation_report, regression_report, approval_report


def test_applies_approved_fix_and_creates_backup(tmp_path):

    source_file = tmp_path / "sample.py"

    original_code = (
        "def calculate(a, b):\n"
        "    return a - b\n"
    )

    corrected_code = (
        "def calculate(a, b):\n"
        "    return a + b\n"
    )

    source_file.write_text(original_code, encoding="utf-8")

    validation, regression, approval = create_reports(
        original_code,
        corrected_code
    )

    agent = SafeFileApplier()

    result = agent.apply_fix(
        source_file,
        validation,
        regression,
        approval,
        original_code
    )

    assert result["status"] == "FIX_APPLIED"
    assert result["file_modified"] is True

    assert source_file.read_text(
        encoding="utf-8"
    ) == corrected_code

    backup = tmp_path / Path(result["backup"]).name

    assert backup.exists()

    assert backup.read_text(
        encoding="utf-8"
    ) == original_code


def test_rejects_unapproved_fix(tmp_path):

    source_file = tmp_path / "sample.py"

    original_code = "print('Hello')\n"
    corrected_code = "print('World')\n"

    source_file.write_text(original_code, encoding="utf-8")

    validation, regression, approval = create_reports(
        original_code,
        corrected_code
    )

    approval["status"] = "REJECTED"
    approval["approved"] = False

    result = SafeFileApplier().apply_fix(
        source_file,
        validation,
        regression,
        approval,
        original_code
    )

    assert result["status"] == "REJECTED"

    assert source_file.read_text(
        encoding="utf-8"
    ) == original_code


def test_rejects_failed_validation(tmp_path):

    source_file = tmp_path / "sample.py"

    original_code = "print('Hello')\n"
    corrected_code = "print('World')\n"

    source_file.write_text(original_code, encoding="utf-8")

    validation, regression, approval = create_reports(
        original_code,
        corrected_code
    )

    validation["status"] = "REVIEW_REQUIRED"

    result = SafeFileApplier().apply_fix(
        source_file,
        validation,
        regression,
        approval,
        original_code
    )

    assert result["status"] == "REJECTED"

    assert source_file.read_text(
        encoding="utf-8"
    ) == original_code


def test_rejects_failed_regression(tmp_path):

    source_file = tmp_path / "sample.py"

    original_code = "print('Hello')\n"
    corrected_code = "print('World')\n"

    source_file.write_text(original_code, encoding="utf-8")

    validation, regression, approval = create_reports(
        original_code,
        corrected_code
    )

    regression["status"] = "REGRESSION_DETECTED"

    result = SafeFileApplier().apply_fix(
        source_file,
        validation,
        regression,
        approval,
        original_code
    )

    assert result["status"] == "REJECTED"

    assert source_file.read_text(
        encoding="utf-8"
    ) == original_code


def test_rejects_modified_original_file(tmp_path):

    source_file = tmp_path / "sample.py"

    original_code = "print('Hello')\n"
    corrected_code = "print('World')\n"

    source_file.write_text(original_code, encoding="utf-8")

    validation, regression, approval = create_reports(
        original_code,
        corrected_code
    )

    source_file.write_text(
        "print('Changed')\n",
        encoding="utf-8"
    )

    result = SafeFileApplier().apply_fix(
        source_file,
        validation,
        regression,
        approval,
        original_code
    )

    assert result["status"] == "REJECTED"
    assert result["file_modified"] is False

    assert source_file.read_text(
        encoding="utf-8"
    ) == "print('Changed')\n"


def test_rejects_invalid_python_syntax(tmp_path):

    source_file = tmp_path / "sample.py"

    original_code = "print('Hello')\n"
    corrected_code = "def broken(\n"

    source_file.write_text(original_code, encoding="utf-8")

    validation, regression, approval = create_reports(
        original_code,
        corrected_code
    )

    result = SafeFileApplier().apply_fix(
        source_file,
        validation,
        regression,
        approval,
        original_code
    )

    assert result["status"] == "REJECTED"

    assert source_file.read_text(
        encoding="utf-8"
    ) == original_code


def test_rejects_tampered_corrected_hash(tmp_path):

    source_file = tmp_path / "sample.py"

    original_code = "print('Hello')\n"
    corrected_code = "print('World')\n"

    source_file.write_text(original_code, encoding="utf-8")

    validation, regression, approval = create_reports(
        original_code,
        corrected_code
    )

    approval["corrected_sha256"] = "invalid_hash"

    result = SafeFileApplier().apply_fix(
        source_file,
        validation,
        regression,
        approval,
        original_code
    )

    assert result["status"] == "REJECTED"
    assert result["file_modified"] is False


def test_rejects_tampered_original_hash(tmp_path):

    source_file = tmp_path / "sample.py"

    original_code = "print('Hello')\n"
    corrected_code = "print('World')\n"

    source_file.write_text(original_code, encoding="utf-8")

    validation, regression, approval = create_reports(
        original_code,
        corrected_code
    )

    approval["original_sha256"] = "invalid_hash"

    result = SafeFileApplier().apply_fix(
        source_file,
        validation,
        regression,
        approval,
        original_code
    )

    assert result["status"] == "REJECTED"
    assert result["file_modified"] is False