import json

import pytest

from agents.developer_agent import DeveloperAgent


def test_extract_json():
    content = '{"status": "FIX_PROPOSED"}'

    result = DeveloperAgent.extract_json(content)

    assert result["status"] == "FIX_PROPOSED"


def test_extract_json_with_markdown():
    content = """```json
{
    "status": "FIX_PROPOSED"
}
```"""

    result = DeveloperAgent.extract_json(content)

    assert result["status"] == "FIX_PROPOSED"


def test_extract_json_invalid():
    with pytest.raises(json.JSONDecodeError):
        DeveloperAgent.extract_json("invalid json")


def test_extract_json_wrong_type():
    with pytest.raises(TypeError):
        DeveloperAgent.extract_json(123)


def test_validate_valid_diff():
    source_code = """def add(a, b):
    return a - b
"""

    proposed_diff = """--- a/sample.py
+++ b/sample.py
@@ -1,2 +1,2 @@
 def add(a, b):
-    return a - b
+    return a + b
"""

    result = DeveloperAgent.validate_diff(
        proposed_diff,
        "sample.py",
        source_code,
    )

    assert result is True


def test_validate_invalid_removed_line():
    source_code = """def add(a, b):
    return a - b
"""

    proposed_diff = """--- a/sample.py
+++ b/sample.py
@@ -1,2 +1,2 @@
 def add(a, b):
-    return a * b
+    return a + b
"""

    result = DeveloperAgent.validate_diff(
        proposed_diff,
        "sample.py",
        source_code,
    )

    assert result is False


def test_validate_placeholder_diff():
    source_code = """def add(a, b):
    return a - b
"""

    proposed_diff = """--- a/sample.py
+++ b/sample.py
@@ -1,1 +1,1 @@
-old line
+new line
"""

    result = DeveloperAgent.validate_diff(
        proposed_diff,
        "sample.py",
        source_code,
    )

    assert result is False


def test_validate_wrong_file_name():
    source_code = """def add(a, b):
    return a - b
"""

    proposed_diff = """--- a/other.py
+++ b/other.py
@@ -1,2 +1,2 @@
 def add(a, b):
-    return a - b
+    return a + b
"""

    result = DeveloperAgent.validate_diff(
        proposed_diff,
        "sample.py",
        source_code,
    )

    assert result is False

def test_extract_test_assertions():
    from agents.developer_agent import DeveloperAgent

    test_context = [
        {
            "test_name": "test_add",
            "test_context": (
                "def test_add():\n"
                "    assert add(2, 3) == 5\n"
                "    assert add(1, 1) == 2\n"
            )
        }
    ]

    result = DeveloperAgent.extract_test_assertions(
        test_context
    )

    assert len(result) == 1
    assert result[0]["test_name"] == "test_add"
    assert len(result[0]["assertions"]) == 2


def test_extract_test_assertions_empty_input():
    from agents.developer_agent import DeveloperAgent

    assert DeveloperAgent.extract_test_assertions([]) == []


def test_extract_test_assertions_invalid_python():
    from agents.developer_agent import DeveloperAgent

    test_context = [
        {
            "test_name": "test_invalid",
            "test_context": "def test_invalid(:"
        }
    ]

    result = DeveloperAgent.extract_test_assertions(
        test_context
    )

    assert result == []


def test_extract_test_assertions_ignores_invalid_entries():
    from agents.developer_agent import DeveloperAgent

    result = DeveloperAgent.extract_test_assertions([
        None,
        {"test_name": "test_missing"},
        {
            "test_name": "test_valid",
            "test_context": "def test_valid():\n    assert 2 + 2 == 4"
        }
    ])

    assert len(result) == 1
    assert result[0]["test_name"] == "test_valid"