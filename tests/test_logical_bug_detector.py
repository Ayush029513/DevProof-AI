from agents.logical_bug_detector import LogicalBugDetector


def test_detects_self_comparison(tmp_path):

    file = tmp_path / "sample.py"
    file.write_text(
        "def check(x):\n"
        "    if x == x:\n"
        "        return True\n",
        encoding="utf-8"
    )

    detector = LogicalBugDetector()
    result = detector.analyze_file(file)

    assert result["status"] == "SUCCESS"
    assert any(
        finding["rule"] == "SELF_COMPARISON"
        for finding in result["findings"]
    )


def test_detects_duplicate_boolean_expression(tmp_path):

    file = tmp_path / "sample.py"
    file.write_text(
        "if x and x:\n"
        "    print(x)\n",
        encoding="utf-8"
    )

    detector = LogicalBugDetector()
    result = detector.analyze_file(file)

    assert any(
        finding["rule"] == "DUPLICATE_BOOLEAN_EXPRESSION"
        for finding in result["findings"]
    )


def test_detects_identity_comparison(tmp_path):

    file = tmp_path / "sample.py"
    file.write_text(
        "if x is 10:\n"
        "    print(x)\n",
        encoding="utf-8"
    )

    detector = LogicalBugDetector()
    result = detector.analyze_file(file)

    assert any(
        finding["rule"] == "SUSPICIOUS_IDENTITY_COMPARISON"
        for finding in result["findings"]
    )


def test_detects_return_in_finally(tmp_path):

    file = tmp_path / "sample.py"
    file.write_text(
        "def calculate():\n"
        "    try:\n"
        "        return 10\n"
        "    finally:\n"
        "        return 0\n",
        encoding="utf-8"
    )

    detector = LogicalBugDetector()
    result = detector.analyze_file(file)

    assert any(
        finding["rule"] == "RETURN_IN_FINALLY"
        for finding in result["findings"]
    )


def test_handles_syntax_error(tmp_path):

    file = tmp_path / "sample.py"
    file.write_text(
        "def broken(:\n",
        encoding="utf-8"
    )

    detector = LogicalBugDetector()
    result = detector.analyze_file(file)

    assert result["status"] == "ERROR"


def test_handles_missing_file(tmp_path):

    detector = LogicalBugDetector()

    result = detector.analyze_file(
        tmp_path / "missing.py"
    )

    assert result["status"] == "ERROR"


# Confidence classification tests

def test_self_comparison_has_medium_confidence(tmp_path):

    file = tmp_path / "sample.py"
    file.write_text(
        "if x == x:\n"
        "    print('test')\n",
        encoding="utf-8"
    )

    detector = LogicalBugDetector()
    result = detector.analyze_file(file)

    finding = next(
        f for f in result["findings"]
        if f["rule"] == "SELF_COMPARISON"
    )

    assert finding["confidence"] == "MEDIUM"


def test_duplicate_boolean_has_low_confidence(tmp_path):

    file = tmp_path / "sample.py"
    file.write_text(
        "if x and x:\n"
        "    print('test')\n",
        encoding="utf-8"
    )

    detector = LogicalBugDetector()
    result = detector.analyze_file(file)

    finding = next(
        f for f in result["findings"]
        if f["rule"] == "DUPLICATE_BOOLEAN_EXPRESSION"
    )

    assert finding["confidence"] == "LOW"


def test_identity_comparison_has_high_confidence(tmp_path):

    file = tmp_path / "sample.py"
    file.write_text(
        "if x is 10:\n"
        "    print('test')\n",
        encoding="utf-8"
    )

    detector = LogicalBugDetector()
    result = detector.analyze_file(file)

    finding = next(
        f for f in result["findings"]
        if f["rule"] == "SUSPICIOUS_IDENTITY_COMPARISON"
    )

    assert finding["confidence"] == "HIGH"


def test_return_in_finally_has_high_confidence(tmp_path):

    file = tmp_path / "sample.py"
    file.write_text(
        "def test():\n"
        "    try:\n"
        "        return 1\n"
        "    finally:\n"
        "        return 0\n",
        encoding="utf-8"
    )

    detector = LogicalBugDetector()
    result = detector.analyze_file(file)

    finding = next(
        f for f in result["findings"]
        if f["rule"] == "RETURN_IN_FINALLY"
    )

    assert finding["confidence"] == "HIGH"