import tempfile
from pathlib import Path

from agents.patch_applier import PatchApplier


def test_single_hunk_patch():

    applier = PatchApplier()

    original = (
        "def calculate(a, b):\n"
        "    return a - b\n"
    )

    patch = """--- a/sample.py
+++ b/sample.py
@@ -1,2 +1,2 @@
 def calculate(a, b):
-    return a - b
+    return a + b
"""

    result = applier.apply_unified_diff(
        original,
        patch.splitlines()[2:]
    )

    assert result == (
        "def calculate(a, b):\n"
        "    return a + b\n"
    )


def test_multiple_hunks():

    applier = PatchApplier()

    original = (
        "def first():\n"
        "    return 10\n"
        "\n"
        "def second():\n"
        "    return 20\n"
    )

    patch = """--- a/sample.py
+++ b/sample.py
@@ -1,2 +1,2 @@
 def first():
-    return 10
+    return 100
@@ -4,2 +4,2 @@
 def second():
-    return 20
+    return 200
"""

    result = applier.apply_unified_diff(
        original,
        patch.splitlines()[2:]
    )

    assert result == (
        "def first():\n"
        "    return 100\n"
        "\n"
        "def second():\n"
        "    return 200\n"
    )


def test_invalid_hunk_position():

    applier = PatchApplier()

    original = "return 10\n"

    patch = [
        "@@ -5,1 +5,1 @@",
        "-return 10",
        "+return 20"
    ]

    try:
        applier.apply_unified_diff(original, patch)
        assert False, "Invalid hunk should be rejected."

    except ValueError:
        pass


def test_incorrect_line_count():

    applier = PatchApplier()

    original = "return 10\n"

    patch = [
        "@@ -1,2 +1,1 @@",
        "-return 10",
        "+return 20"
    ]

    try:
        applier.apply_unified_diff(original, patch)
        assert False, "Incorrect line count should be rejected."

    except ValueError:
        pass


def test_source_code_mismatch():

    applier = PatchApplier()

    original = "return 10\n"

    patch = [
        "@@ -1,1 +1,1 @@",
        "-return 50",
        "+return 20"
    ]

    try:
        applier.apply_unified_diff(original, patch)
        assert False, "Mismatched source should be rejected."

    except ValueError:
        pass


def test_original_file_remains_unchanged():

    applier = PatchApplier()

    with tempfile.TemporaryDirectory() as temp_dir:

        source_file = Path(temp_dir) / "sample.py"

        original = "return 10\n"

        source_file.write_text(
            original,
            encoding="utf-8"
        )

        patch = """--- a/sample.py
+++ b/sample.py
@@ -1,1 +1,1 @@
-return 10
+return 20
"""

        result = applier.apply_patch(
            source_file,
            patch
        )

        assert result["status"] == "PATCH_APPLIED"
        assert result["original_modified"] is False

        assert source_file.read_text(
            encoding="utf-8"
        ) == original


def test_file_without_trailing_newline():

    applier = PatchApplier()

    original = "return 10"

    patch = [
        "@@ -1 +1 @@",
        "-return 10",
        "+return 20",
        "\\ No newline at end of file"
    ]

    result = applier.apply_unified_diff(
        original,
        patch
    )

    assert result == "return 20"