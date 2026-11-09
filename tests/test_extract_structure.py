"""Small offline tests for the first two extraction functions.

Run from the project root: python -m unittest discover -s tests -v
"""
import tempfile
import unittest
from pathlib import Path

from extract_structure import create_parser, find_python_files

from extract_structure import (
    create_parser,
    find_python_files,
    read_source,
)

class CreateParserTests(unittest.TestCase):
    def test_parser_recognizes_python_function(self):
        """Python bytes become a syntax tree containing a function definition."""
        parser = create_parser()
        source = b"def greet():\n    return 'hello'\n"

        tree = parser.parse(source)

        self.assertFalse(tree.root_node.has_error)
        function = tree.root_node.named_children[0]
        self.assertEqual(function.type, "function_definition")
        self.assertEqual(function.child_by_field_name("name").text, b"greet")

    def test_parser_reports_invalid_syntax_and_can_be_reused(self):
        """The same parser flags invalid syntax and then parses valid code."""
        parser = create_parser()

        invalid_tree = parser.parse(b"def broken(:\n")
        valid_tree = parser.parse(b"value = 1\n")

        self.assertTrue(invalid_tree.root_node.has_error)
        self.assertFalse(valid_tree.root_node.has_error)


class FindPythonFilesTests(unittest.TestCase):
    def setUp(self):
        """Create a disposable miniature repository for each test."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def write_file(self, relative_path):
        """Create a fixture file and return its Path."""
        path = self.root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# fixture\n", encoding="utf-8")
        return path

    def test_finds_nested_python_and_test_files_in_sorted_order(self):
        """Include source and tests; ignore other extensions and directories."""
        last = self.write_file("z.py")
        nested = self.write_file("package/a.py")
        test_file = self.write_file("tests/test_example.py")
        self.write_file("README.md")
        (self.root / "not_a_file.py").mkdir()

        result = find_python_files(self.root)

        self.assertEqual(result, sorted([last, nested, test_file]))

    def test_excludes_environment_and_build_directories(self):
        """Excluded directory names apply both at the root and deeper down."""
        keep = self.write_file("package/module.py")
        self.write_file(".venv/lib/dependency.py")
        self.write_file("package/build/generated.py")
        self.write_file("__pycache__/cached.py")

        self.assertEqual(find_python_files(self.root), [keep])

    def test_ignores_symbolic_links(self):
        """Return the real file once, without its symbolic-link alias."""
        real_file = self.write_file("module.py")
        (self.root / "alias.py").symlink_to(real_file)

        self.assertEqual(find_python_files(self.root), [real_file])

    def test_empty_directory_returns_empty_list(self):
        """A directory containing no Python files produces an empty list."""
        self.assertEqual(find_python_files(self.root), [])


class ReadSourceTests(unittest.TestCase):
    def setUp(self):
        """Create a temporary directory for each test."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_reads_utf8_source(self):
        """UTF-8 source is returned as UTF-8 bytes."""
        path = self.root / "example.py"
        expected = "message = 'Hello'\n".encode("utf-8")
        path.write_bytes(expected)

        result = read_source(path)

        self.assertIsInstance(result, bytes)
        self.assertEqual(result, expected)

    def test_converts_declared_latin1_to_utf8(self):
        """Source with a Latin-1 declaration is converted to UTF-8."""
        path = self.root / "example.py"
        text = "# coding: latin-1\nmessage = 'café'\n"
        path.write_bytes(text.encode("latin-1"))

        result = read_source(path)

        self.assertEqual(result, text.encode("utf-8"))

    def test_missing_file_raises_error(self):
        """A missing file raises an error rather than returning empty code."""
        path = self.root / "missing.py"

        with self.assertRaises(FileNotFoundError):
            read_source(path)


if __name__ == "__main__":
    unittest.main()
