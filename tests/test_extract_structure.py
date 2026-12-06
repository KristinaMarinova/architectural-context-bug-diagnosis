"""Small offline tests for the structure extraction helpers.

Run from the project root: python -m unittest discover -s tests -v
"""
import tempfile
import unittest
from pathlib import Path

from src.maps.extract_structure import (
    create_parser,
    extract_file,
    find_python_files,
    read_source,
    node_text,
    extract_definitions,
    extract_imported_names,
    extract_imports,
    extract_structure,
)

from unittest.mock import patch, sentinel

class CreateParserTests(unittest.TestCase):
    def test_parser_recognizes_python_function(self):
        """Python bytes become a syntax tree containing a function definition."""
        parser = create_parser()
        source = b"def greet():\n    return 'hello'\n"

        tree = parser.parse(source)

        self.assertFalse(tree.root_node.has_error)
        function = tree.root_node.named_children[0]
        self.assertEqual(function.type, "function_definition")
        name_node = function.child_by_field_name("name")
        assert name_node is not None, "Expected a function name node"
        self.assertEqual(name_node.text, b"greet")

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


class NodeTextTests(unittest.TestCase):
    def test_extracts_function_name(self):
        """The name node produces only the function name."""
        source = b"def greet():\n    return 'hello'\n"
        parser = create_parser()

        tree = parser.parse(source)
        function_node = tree.root_node.named_children[0]
        name_node = function_node.child_by_field_name("name")

        assert name_node is not None, "Expected a function name node"

        result = node_text(name_node, source)

        self.assertEqual(result, "greet")

    def test_extracts_unicode_text_using_byte_offsets(self):
        """Extraction remains correct when preceding text is multibyte."""
        source = 'message = "café"; other = "ciao 👋"\n'.encode("utf-8")
        parser = create_parser()

        tree = parser.parse(source)

        # The second statement is: other = "ciao 👋"
        second_statement = tree.root_node.named_children[1]
        assignment_node = second_statement.named_children[0]
        value_node = assignment_node.child_by_field_name("right")

        assert value_node is not None, "Expected an assignment value node"

        result = node_text(value_node, source)

        self.assertEqual(result, '"ciao 👋"')


class ExtractImportsTests(unittest.TestCase):
    def test_collects_plain_and_from_imports(self):
        """Record complete information for both main import forms."""
        source = (
            "import numpy as np\n"
            "from pathlib import Path\n"
        ).encode("utf-8")
        tree = create_parser().parse(source)

        result = extract_imports(tree.root_node, source)

        self.assertEqual(
            result,
            [
                {
                    "kind": "import",
                    "module": None,
                    "relative_level": 0,
                    "names": [{"name": "numpy", "alias": "np"}],
                    "line": 1,
                    "text": "import numpy as np",
                },
                {
                    "kind": "from",
                    "module": "pathlib",
                    "relative_level": 0,
                    "names": [{"name": "Path", "alias": None}],
                    "line": 2,
                    "text": "from pathlib import Path",
                },
            ],
        )

    def test_records_relative_import_levels(self):
        """Separate leading dots from the relative module name."""
        examples = [
            ("from .utils import helper\n", "utils", 1),
            ("from ..utils import helper\n", "utils", 2),
            ("from . import helper\n", "", 1),
        ]

        for statement, expected_module, expected_level in examples:
            with self.subTest(statement=statement):
                source = statement.encode("utf-8")
                tree = create_parser().parse(source)

                result = extract_imports(tree.root_node, source)

                self.assertEqual(len(result), 1)
                self.assertEqual(result[0]["module"], expected_module)
                self.assertEqual(
                    result[0]["relative_level"],
                    expected_level,
                )
                self.assertEqual(
                    result[0]["names"],
                    [{"name": "helper", "alias": None}],
                )

    def test_collects_imports_inside_functions(self):
        """Find nested imports and preserve their original line numbers."""
        source = (
            "def load():\n"
            "    import json\n"
        ).encode("utf-8")
        tree = create_parser().parse(source)

        result = extract_imports(tree.root_node, source)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["line"], 2)
        self.assertEqual(
            result[0]["names"],
            [{"name": "json", "alias": None}],
        )

    def test_returns_empty_list_without_imports(self):
        """Code without imports produces an empty list."""
        source = b"value = 42\n"
        tree = create_parser().parse(source)

        result = extract_imports(tree.root_node, source)

        self.assertEqual(result, [])


class ExtractDefinitionsTests(unittest.TestCase):
    def test_extracts_class_and_method(self):
        """Methods include their class name and correct source lines."""
        source = (
            "class Calculator:\n"
            "    def add(self, a, b):\n"
            "        return a + b\n"
        ).encode("utf-8")

        tree = create_parser().parse(source)

        result = extract_definitions(tree.root_node, source)

        self.assertEqual(
            result,
            [
                {
                    "kind": "class",
                    "name": "Calculator",
                    "qualified_name": "Calculator",
                    "start_line": 1,
                    "end_line": 3,
                },
                {
                    "kind": "function",
                    "name": "add",
                    "qualified_name": "Calculator.add",
                    "start_line": 2,
                    "end_line": 3,
                },
            ],
        )

    def test_tracks_nested_functions_without_leaking_scope(self):
        """Nested names retain their parent; later functions stay separate."""
        source = (
            "def outer():\""
            "\n"
            "    def inner():\n"
            "        pass\n"
            "    return inner\n"
            "\n"
            "def independent():\n"
            "    pass\n"
        ).encode("utf-8")

        tree = create_parser().parse(source)

        result = extract_definitions(tree.root_node, source)

        self.assertEqual(
            [definition["qualified_name"] for definition in result],
            ["outer", "outer.inner", "independent"],
        )

    def test_returns_empty_list_when_there_are_no_definitions(self):
        """Assignments alone do not produce class or function definitions."""
        source = b"value = 42\n"
        tree = create_parser().parse(source)

        result = extract_definitions(tree.root_node, source)

        self.assertEqual(result, [])


class ExtractImportedNamesTests(unittest.TestCase):
    def test_extracts_plain_imports_and_aliases(self):
        """Preserve dotted module names and explicitly declared aliases."""
        source = b"import os, xml.etree, numpy as np\n"
        tree = create_parser().parse(source)
        import_node = tree.root_node.named_children[0]

        result = extract_imported_names(import_node, source)

        self.assertEqual(
            result,
            [
                {"name": "os", "alias": None},
                {"name": "xml.etree", "alias": None},
                {"name": "numpy", "alias": "np"},
            ],
        )

    def test_extracts_names_from_a_from_import(self):
        """Extract imported objects without including the source module."""
        source = b"from pathlib import Path, PurePath as Pure\n"
        tree = create_parser().parse(source)
        import_node = tree.root_node.named_children[0]

        result = extract_imported_names(import_node, source)

        self.assertEqual(
            result,
            [
                {"name": "Path", "alias": None},
                {"name": "PurePath", "alias": "Pure"},
            ],
        )

    def test_extracts_wildcard_import(self):
        """Represent a wildcard explicitly without guessing its contents."""
        source = b"from package import *\n"
        tree = create_parser().parse(source)
        import_node = tree.root_node.named_children[0]

        result = extract_imported_names(import_node, source)

        self.assertEqual(
            result,
            [{"name": "*", "alias": None}],
        )


class ExtractFileTests(unittest.TestCase):
    def test_nested_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "pkg" / "reader.py"
            path.parent.mkdir()
            path.write_text("from . import helpers\nclass Reader:\n    def read(self): pass\n")
            result = extract_file(path, root, create_parser())

        self.assertEqual(set(result), {"path", "parse_has_errors", "definitions", "imports"})
        self.assertEqual(result["path"], "pkg/reader.py")
        self.assertFalse(result["parse_has_errors"])
        self.assertEqual([d["qualified_name"] for d in result["definitions"]], ["Reader", "Reader.read"])
        self.assertEqual(len(result["imports"]), 1)

    def test_syntax_error_keeps_valid_definitions(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "broken.py"
            path.write_text("def ok(): pass\nx = (\n")
            result = extract_file(path, root, create_parser())

        self.assertTrue(result["parse_has_errors"])
        self.assertEqual(result["definitions"][0]["qualified_name"], "ok")


class ExtractStructureTests(unittest.TestCase):
    def setUp(self):
        """Create a temporary repository for each test."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_collects_results_in_order_and_reuses_parser(self):
        """Pass each file to the extractor using the same parser."""
        first = self.root / "a.py"
        second = self.root / "b.py"
        first.write_text("a = 1\n", encoding="utf-8")
        second.write_text("b = 2\n", encoding="utf-8")

        expected_files = [
            {
                "path": "a.py",
                "parse_has_errors": False,
                "definitions": [],
                "imports": [],
            },
            {
                "path": "b.py",
                "parse_has_errors": False,
                "definitions": [],
                "imports": [],
            },
        ]

        with (
            patch(
                "src.maps.extract_structure.create_parser",
                return_value=sentinel.parser,
            ) as mock_parser,
            patch(
                "src.maps.extract_structure.extract_file",
                create=True,
                side_effect=expected_files,
            ) as mock_extract,
        ):
            result = extract_structure(self.root)

        self.assertEqual(result["schema_version"], 1)
        self.assertEqual(result["files"], expected_files)
        self.assertEqual(result["errors"], [])
        mock_parser.assert_called_once_with()

        self.assertEqual(
            [call.args for call in mock_extract.call_args_list],
            [
                (first, self.root, sentinel.parser),
                (second, self.root, sentinel.parser),
            ],
        )

    def test_continues_after_a_file_failure(self):
        """Record an unreadable file and still analyze the next file."""
        (self.root / "a.py").write_text("a = 1\n", encoding="utf-8")
        (self.root / "b.py").write_text("b = 2\n", encoding="utf-8")

        successful_result = {
            "path": "b.py",
            "parse_has_errors": False,
            "definitions": [],
            "imports": [],
        }

        with patch(
                "src.maps.extract_structure.extract_file",
                create=True,
                side_effect=[
                    OSError("Cannot read file"),
                    successful_result,
                ],
        ):
            result = extract_structure(self.root)

        self.assertEqual(result["files"], [successful_result])
        self.assertEqual(
            result["errors"],
            [
                {
                    "path": "a.py",
                    "type": "OSError",
                    "message": "Cannot read file",
                }
            ],
        )

    def test_empty_repository_returns_empty_results(self):
        """An empty directory produces no files and no errors."""
        result = extract_structure(self.root)

        self.assertEqual(
            result,
            {"schema_version": 1, "files": [], "errors": []},
        )

    def test_missing_directory_raises_error(self):
        """Reject a missing repository instead of reporting empty results."""
        with self.assertRaises(NotADirectoryError):
            extract_structure(self.root / "missing")


if __name__ == "__main__":
    unittest.main()
