"""Check localization scoring on small, synthetic Python patches."""
import unittest

from src.localization import first_suspect, score, targets


class LocalizationTests(unittest.TestCase):
    def test_rank_over_intro_and_runner_up(self):
        text = "See other.py\n1. A.py::C.wrong\n2. B.py::C.right"
        self.assertEqual(first_suspect(text)[:2], ("A.py", "C.wrong"))

    def test_shared_file(self):
        text = "Ranked suspects (all in `a/b.py`):\n1. **`check`**\n2. foo()"
        self.assertEqual(first_suspect(text)[:2], ("a/b.py", "check"))

    def test_nested_function_with_call_parentheses(self):
        """Recognize a nested call without giving credit to a second suspect."""
        for joiner in ("’s nested ", " / nested "):
            text = f"1. `parser.py` — `outer()`{joiner}`inner()`"
            self.assertEqual(first_suspect(text)[:2], ("parser.py", "outer.inner"))
        separate = "1. `parser.py` — `outer()` and `inner()`"
        self.assertEqual(first_suspect(separate)[:2], ("parser.py", "outer"))

    def test_nested_and_shifted_hunk(self):
        source = b"# header\ndef outer():\n    def inner():\n        return 1\n"
        diff = "@@ -2,2 +2,2 @@\n     def inner():\n-        return 1\n+        return 2"
        self.assertEqual(targets(diff, source)["functions"], ["outer.inner"])

    def test_new_method_does_not_match_neighbor(self):
        source = b"def old():\n    pass\n"
        diff = "@@ -1,2 +1,4 @@\n+def new():\n+    pass\n def old():\n     pass"
        gold = {"a.py": targets(diff, source)}
        self.assertEqual(score("a.py", "old", gold), (True, None))

    def test_insertion_inside_function(self):
        source = b"def f():\n    pass\n"
        diff = "@@ -1,2 +1,3 @@\n def f():\n+    log()\n     pass"
        self.assertEqual(targets(diff, source)["functions"], ["f"])

    def test_ambiguous_method_and_wrong_path(self):
        gold = {"a.py": {"functions": ["A.f"], "symbols": ["A.f", "B.f"]}}
        self.assertEqual(score("a.py", "f", gold), (True, False))
        self.assertEqual(score("a.py", "A.f", gold), (True, True))
        self.assertEqual(score("b.py", "A.f", gold), (False, False))
        self.assertEqual(score(None, None, gold), (None, None))

    def test_unverified_patch_rejected(self):
        with self.assertRaises(ValueError):
            targets("@@ -1 +1 @@\n-bad\n+good", b"other\n")
