"""Render a repository's Python files as a text tree with direct import links."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from io import StringIO
from itertools import pairwise
from pathlib import Path, PurePosixPath
from posixpath import relpath

from rich.console import Console
from rich.tree import Tree

MAX_FOLDER_DEPTH = 2
FILES_PER_FOLDER = 3
IMPORTS_PER_FILE = 3


def file_line(path, imports, full):
    # Two files in the same folder can refer to each other by filename alone.
    """Format a filename and its direct imports as one tree label.

    Args:
        path (PurePosixPath): Repository-relative path of the importing file.
        imports (list[str]): Repository-relative paths of imported files.
        full (bool): Whether to show all imports instead of applying the limit.

    Returns:
        str: Filename with sorted import paths relative to its parent directory.
        An ellipsis indicates omitted imports in compact mode.
    """
    labels = [relpath(target, path.parent) for target in sorted(imports)]
    if not labels:
        return path.name

    if not full and len(labels) > IMPORTS_PER_FILE:
        labels = labels[:IMPORTS_PER_FILE] + ["…"]

    return f"{path.name} → imports " + ", ".join(labels)


def render_tree(dependencies, folder=".", full=False):
    """Render a dependency map as a directory tree with import annotations.

    In compact mode, limit folder depth, files per folder, and imports per
    file. Select files by incoming import count, breaking ties by path.

    Args:
        dependencies (dict[str, list[str]]): Files and their direct import links.
        folder (str): Repository-relative folder to display. Defaults to root.
        full (bool): Whether to disable the compact display limits.

    Returns:
        str: Plain-text tree with relative import labels and a trailing newline.

    Raises:
        ValueError: If a requested non-root folder contains no mapped files.
    """
    root = PurePosixPath(folder)
    files_by_folder = defaultdict(dict)
    subfolders = defaultdict(set)

    for name, imports in dependencies.items():
        path = PurePosixPath(name)
        if root in path.parents:
            files_by_folder[path.parent][path] = imports

            # For a/b/file.py, register b under a, and a under the root.
            for child, parent in pairwise(path.parents):
                subfolders[parent].add(child)

    if root.parts and not files_by_folder:
        raise ValueError(f"Folder is absent from the dependency map: {folder}")

    # Count how many other files in the repository import each file.
    # When a folder has too many files to show, the compact tree keeps
    # the ones with the highest counts.
    imported_by = Counter(target for imports in dependencies.values() for target in imports)

    def add_children(branch, directory, depth):
        """Append a directory's visible contents to a tree branch recursively.

        Apply the enclosing render settings and mark omitted contents with
        an ellipsis.

        Args:
            branch (Tree): Rich tree branch to populate.
            directory (PurePosixPath): Repository-relative directory being rendered.
            depth (int): Directory depth relative to the requested root, starting at zero.

        Returns:
            None: The supplied branch is populated in place.
        """
        folders = subfolders[directory]
        files = files_by_folder[directory]

        # Each recursive call draws one subfolder, one level deeper in the tree.
        if full or depth < MAX_FOLDER_DEPTH:
            for child in sorted(folders):
                add_children(branch.add(child.name + "/"), child, depth + 1)

        visible = files

        if not full:
            # Pick the most imported files first. If counts match, use alphabetical order.
            ranked = sorted(files, key=lambda path: (-imported_by[str(path)], path))
            visible = ranked[:FILES_PER_FOLDER]

        for path in sorted(visible):
            branch.add(file_line(path, files[path], full))

        # An ellipsis means this folder has more files or subfolders than we showed.
        if len(branch.children) < len(files) + len(folders):
            branch.add("…")

    tree = Tree(f"{root}/")
    add_children(tree, root, 0)

    # Render literal paths to a text file independently of terminal width or colors.
    output = StringIO()
    console = Console(file=output, width=sys.maxsize, color_system=None, markup=False, emoji=False)
    console.print(tree)
    return output.getvalue()


def main():
    """Render a saved dependency map to a text file from the command line.

    Read map and output positional arguments, with optional --folder and
    --full settings. Create the output parent directory when needed.

    Returns:
        None: The rendered tree is written to the output file.

    Raises:
        SystemExit: If command-line arguments are invalid.
        OSError: If input cannot be read or output cannot be written.
        json.JSONDecodeError: If the dependency map is not valid JSON.
        ValueError: If the requested folder contains no mapped files.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--folder", default=".")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()

    dependencies = json.loads(args.map.read_text(encoding="utf-8"))
    tree = render_tree(dependencies, args.folder, args.full)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(tree, encoding="utf-8")


if __name__ == "__main__":
    main()
