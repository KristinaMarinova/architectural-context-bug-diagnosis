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


def extract_structure(source_folder: Path) -> dict:
    pass