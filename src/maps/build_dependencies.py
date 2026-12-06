import argparse
import json
from importlib.util import resolve_name
from pathlib import Path


def create_module_to_path_dictionary(files):
    """Associate Python module names with repository file paths.

    Convert path separators to dots and map package __init__.py files to
    their enclosing package names.

    Args:
        files (list[dict]): Extracted file records with repository-relative paths.

    Returns:
        dict[str, str]: Module names mapped to their relative file paths.
    """
    module_to_path = {}

    for file_record in files:
        path = file_record["path"]

        if path.endswith("/__init__.py"):
            module_path = path.removesuffix("/__init__.py")
        else:
            module_path = path.removesuffix(".py")

        module_name = module_path.replace("/", ".")
        module_to_path[module_name] = path

    return module_to_path


def resolve_import(import_record, package, module_to_path):
    """Resolve an import record to known files in the repository.

    Use the containing package to resolve relative imports. For from imports,
    prefer a matching submodule and otherwise use the source module's file.

    Args:
        import_record (dict): Extracted import kind, module, relative level,
            and imported names.
        package (str): Dotted name of the package containing the importing file.
        module_to_path (dict[str, str]): Known modules and their file paths.

    Returns:
        set[str]: Matching repository-relative paths. Imports without a match
        or with invalid relative resolution contribute no paths.
    """
    imported_paths = set()

    # Example: import astropy.modeling.core
    if import_record["kind"] == "import":
        for imported in import_record["names"]:
            module_name = imported["name"]
            if module_name in module_to_path:
                imported_paths.add(module_to_path[module_name])
        return imported_paths

    # In astropy.modeling, "from .core import Model" resolves .core to astropy.modeling.core.
    module_name = import_record["module"] or ""
    dots = "." * import_record["relative_level"]
    try:
        module_name = resolve_name(dots + module_name, package)
    except ImportError:
        return imported_paths

    for imported in import_record["names"]:
        imported_name = imported["name"]
        submodule = f"{module_name}.{imported_name}"
        
        if submodule in module_to_path:  # from astropy.modeling import core
            imported_paths.add(module_to_path[submodule])
        elif module_name in module_to_path:  # from astropy.modeling.core import Model
            imported_paths.add(module_to_path[module_name])

    return imported_paths


def build_dependency_map(files):
    """Build direct file dependencies from extracted Python imports.

    Args:
        files (list[dict]): Extracted file records containing paths and imports.

    Returns:
        dict[str, list[str]]: Each file mapped to sorted, unique imported file
        paths, excluding links to itself. Files without matches have empty lists.
    """
    module_to_path = create_module_to_path_dictionary(files)
    dependencies = {}

    for file_record in files:
        path = file_record["path"]
        folders = path.split("/")[:-1]
        package = ".".join(folders)
        imported_paths = set()

        for import_record in file_record["imports"]:
            paths_for_this_import = resolve_import(import_record, package, module_to_path)
            imported_paths.update(paths_for_this_import)

        imported_paths.discard(path)
        dependencies[path] = sorted(imported_paths)

    return dependencies


def main():
    """Build a dependency map from the supplied case's saved structure JSON.

    Returns:
        None: The dependency map is written to disk.

    Raises:
        OSError: If the input file cannot be read or the output cannot be written.
        json.JSONDecodeError: If the input is not valid JSON.
    """
    parser = argparse.ArgumentParser(description="Resolve file imports from an extracted structure.")
    parser.add_argument("structure", type=Path)
    parser.add_argument("output", type=Path)
    arguments = parser.parse_args()

    structure = json.loads(arguments.structure.read_text(encoding="utf-8"))
    dependencies = build_dependency_map(structure["files"])

    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(dependencies, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
