import argparse
import io
import json
import tokenize
from pathlib import Path

import tree_sitter_python
from tree_sitter import Language, Node, Parser


EXCLUDED_DIRECTORIES = {
    ".git",
    ".venv",
    ".venv-baseline",
    "venv",
    "__pycache__",
    ".tox",
    "build",
    "dist",
}


def create_parser() -> Parser:
    """Create a Tree-sitter parser configured for Python source code.

    Returns:
        Parser: A parser that can be reused across multiple Python files.
    """
    python_language = Language(tree_sitter_python.language())
    return Parser(python_language)


def find_python_files(source_folder: Path) -> list[Path]:
    """Find Python files in a repository snapshot.

    Skip configured directories and symbolic-link files. Include test files
    and return paths in a stable order.

    Args:
        source_folder (Path): Root directory of the repository snapshot.

    Returns:
        list[Path]: Sorted paths to the Python files to analyze.
    """
    python_files = []

    for path in source_folder.rglob("*.py"):
        relative_path = path.relative_to(source_folder)

        if any(
                part in EXCLUDED_DIRECTORIES
                for part in relative_path.parts[:-1]
        ):
            continue

        # Do not follow files pointing outside the snapshot.
        if path.is_symlink() or not path.is_file():
            continue

        python_files.append(path)

    return sorted(python_files)


def read_source(path: Path) -> bytes:
    """Read a Python source file and return its contents as UTF-8 bytes.

    Respect Python encoding declarations before converting the source
    to UTF-8. Read the code without executing it.

    Args:
        path (Path): Python source file to read.

    Returns:
        bytes: Source code encoded as UTF-8.

    Raises:
        OSError: If the file cannot be read.
        SyntaxError: If its encoding declaration is invalid.
        UnicodeError: If decoding or encoding fails.
    """
    raw_bytes = path.read_bytes()

    encoding, _ = tokenize.detect_encoding(
        io.BytesIO(raw_bytes).readline
    )

    text = raw_bytes.decode(encoding)

    return text.encode("utf-8")


def node_text(node: Node, source: bytes) -> str:
    """Return the source text represented by a Tree-sitter node.

    Args:
        node (Node): Syntax-tree node whose text should be extracted.
        source (bytes): The exact UTF-8 bytes used to parse the tree.

    Returns:
        str: Decoded source text between the node's byte offsets.
    """
    return source[node.start_byte:node.end_byte].decode("utf-8")


def extract_imported_names(node: Node, source: bytes) -> list[dict]:
    """Extract imported names and aliases from an import statement.

    Args:
        node (Node): An import_statement or import_from_statement node.
        source (bytes): The exact UTF-8 bytes used to parse the tree.

    Returns:
        list[dict]: Imported names with their aliases, or None when
        no alias is present. Wildcard imports use "*" as their name.
    """
    imported_names = []

    for name_node in node.children_by_field_name("name"):
        if name_node.type == "aliased_import":
            original_node = name_node.child_by_field_name("name")
            alias_node = name_node.child_by_field_name("alias")

            if original_node is None or alias_node is None:
                continue

            imported_names.append(
                {
                    "name": node_text(original_node, source),
                    "alias": node_text(alias_node, source),
                }
            )
        else:
            imported_names.append(
                {
                    "name": node_text(name_node, source),
                    "alias": None,
                }
            )

    for child in node.named_children:
        if child.type == "wildcard_import":
            imported_names.append({"name": "*", "alias": None})

    return imported_names


def extract_imports(root_node: Node, source: bytes) -> list[dict]:
    """Collect import statements from a Python syntax tree.

    Include imports nested inside functions, classes, or conditions.
    Record their syntax without resolving modules to repository files.

    Args:
        root_node (Node): Root of the syntax tree to inspect.
        source (bytes): The exact UTF-8 bytes used to parse the tree.

    Returns:
        list[dict]: Imports in source order, including their kind,
        source module, relative level, imported names, line, and text.
        Plain imports have no source module; their modules appear
        directly in the names list.
    """
    imports = []

    def visit(node: Node) -> None:
        """Visit syntax nodes and append import records to the shared list.

        Args:
            node (Node): Current syntax-tree node to inspect recursively.

        Returns:
            None: Collected imports are appended to the enclosing imports list.
        """
        if node.type in {"import_statement", "import_from_statement"}:
            module = None
            relative_level = 0

            if node.type == "import_from_statement":
                module_node = node.child_by_field_name("module_name")

                if module_node is not None:
                    module_text = node_text(module_node, source)
                    module = module_text.lstrip(".")
                    relative_level = len(module_text) - len(module)

            imports.append(
                {
                    "kind": (
                        "from"
                        if node.type == "import_from_statement"
                        else "import"
                    ),
                    "module": module,
                    "relative_level": relative_level,
                    "names": extract_imported_names(node, source),
                    "line": node.start_point.row + 1,
                    "text": node_text(node, source),
                }
            )
            return

        for child in node.named_children:
            visit(child)

    visit(root_node)
    return imports


def extract_definitions(root_node: Node, source: bytes) -> list[dict]:
    """Extract class and function definitions from a Python syntax tree.

    Include nested definitions and methods. Represent methods as functions,
    using their enclosing class or function names in the qualified name.

    Args:
        root_node (Node): Root of the syntax tree to inspect.
        source (bytes): The exact UTF-8 bytes used to parse the tree.

    Returns:
        list[dict]: Definitions in source order, with their kind, name,
        qualified name, and inclusive one-based start and end lines.
    """
    definitions = []

    def visit(node: Node, scope: tuple[str, ...]) -> None:
        """Visit syntax nodes and record definitions with their enclosing scope.

        Args:
            node (Node): Current syntax-tree node to inspect recursively.
            scope (tuple[str, ...]): Names of the enclosing classes and functions.

        Returns:
            None: Records are appended to the enclosing definitions list.
        """
        child_scope = scope

        if node.type in {"class_definition", "function_definition"}:
            name_node = node.child_by_field_name("name")

            if name_node is not None:
                name = node_text(name_node, source)
                child_scope = scope + (name,)

                # Tree-sitter uses zero-based positions and an exclusive end.
                end_row, end_column = node.end_point
                end_line = end_row + (1 if end_column > 0 else 0)

                definitions.append(
                    {
                        "kind": (
                            "class"
                            if node.type == "class_definition"
                            else "function"
                        ),
                        "name": name,
                        "qualified_name": ".".join(child_scope),
                        "start_line": node.start_point.row + 1,
                        "end_line": end_line,
                    }
                )

        for child in node.named_children:
            visit(child, child_scope)

    visit(root_node, ())
    return definitions


def extract_file(path: Path, source_folder: Path, parser: Parser) -> dict:
    """Extract definitions and imports from one repository file.

    Args:
        path (Path): Python source file to analyze.
        source_folder (Path): Repository root used to make the file path relative.
        parser (Parser): Reusable Tree-sitter parser configured for Python.

    Returns:
        dict: Relative POSIX path, definitions, imports, and a flag indicating
        whether Tree-sitter detected syntax errors.

    Raises:
        OSError: If the source file cannot be read.
        SyntaxError: If its encoding declaration is invalid.
        UnicodeError: If decoding or encoding fails.
        ValueError: If path is not relative to source_folder.
    """
    source = read_source(path)
    root = parser.parse(source).root_node

    return {
        "path": path.relative_to(source_folder).as_posix(),
        "definitions": extract_definitions(root, source),
        "imports": extract_imports(root, source),
        "parse_has_errors": root.has_error
    }


def extract_structure(source_folder: Path) -> dict:
    """Extract structural information from a Python repository snapshot.

    Reuse one parser across files and record individual file failures
    without stopping the analysis of the remaining files.

    Args:
        source_folder (Path): Root directory of the repository snapshot.

    Returns:
        dict: Schema version, successfully analyzed files, and file errors.
        Paths in file errors are relative to the repository root.

    Raises:
        NotADirectoryError: If source_folder is not an existing directory.
    """
    if not source_folder.is_dir():
        raise NotADirectoryError(
            f"Repository directory does not exist or is not a directory: "
            f"{source_folder}"
        )

    parser = create_parser()
    files = []
    errors = []

    for path in find_python_files(source_folder):
        try:
            file_result = extract_file(path, source_folder, parser)
        except (OSError, UnicodeError, SyntaxError, RecursionError) as error:
            errors.append(
                {
                    "path": path.relative_to(source_folder).as_posix(),
                    "type": type(error).__name__,
                    "message": str(error),
                }
            )
        else:
            files.append(file_result)

    return {
        "schema_version": 1,
        "files": files,
        "errors": errors,
    }


def main():
    """Extract repository structure and save it as JSON from the command line.

    Read the source_folder and output positional arguments, create the output
    parent directory if needed, and print the saved file's location.

    Returns:
        None: The extracted structure is written to the output file.

    Raises:
        SystemExit: If command-line arguments or the source directory are invalid.
        OSError: If the output directory or file cannot be written.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("source_folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    if not args.source_folder.is_dir():
        parser.error("source_folder must be an existing directory")

    structure = extract_structure(args.source_folder)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(structure, indent=2) + "\n", encoding="utf-8")
    
    print(f"saved structure to {args.output}")


if __name__ == "__main__":
    main()
