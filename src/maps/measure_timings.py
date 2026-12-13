"""Measure an existing map using a local source snapshot."""

import argparse
import json
from pathlib import Path
from time import perf_counter

from src.cases.load_case import DATASET_REVISION
from src.maps.build_dependencies import build_dependency_map
from src.maps.extract_structure import extract_structure
from src.maps.render_dependency_tree import render_tree
from src.run_paths import get_case_directory


def measure_map_timing(case_id, source_folder):
    """Save one new timing only if the rebuilt map matches the saved map."""
    source_folder = Path(source_folder)
    maps_folder = get_case_directory(case_id) / "maps"
    timing_path = maps_folder / "timing.json"

    if timing_path.exists():
        raise FileExistsError(f"Timing already exists: {timing_path}")

    if not source_folder.is_dir():
        raise NotADirectoryError(f"Local source snapshot is missing: {source_folder}")

    # Load the saved map before timing, so this read is not counted.
    saved_tree = (maps_folder / "tree.txt").read_bytes()

    # perf_counter acts as a stopwatch for the three map-building stages.
    started = perf_counter()

    structure = extract_structure(source_folder)
    extracted = perf_counter()

    dependencies = build_dependency_map(structure["files"])
    resolved = perf_counter()

    tree = render_tree(dependencies)
    rendered = perf_counter()

    # Compare after timing, to verify that we measured the same map as before.
    if not structure["files"] or not tree.strip():
        raise ValueError(f"Map is empty for {case_id}")

    if tree.encode("utf-8") != saved_tree:
        raise ValueError(f"Rebuilt map differs from the saved map for {case_id}")

    record = {
        "source_snapshot": source_folder.name,
        "dataset_revision": DATASET_REVISION,

        "extraction_seconds": extracted - started,
        "dependency_seconds": resolved - extracted,
        "render_seconds": rendered - resolved,
        "map_build_seconds": rendered - started,

        "python_files": len(structure["files"]),
        "file_errors": len(structure["errors"]),
    }

    # Exclusive creation also prevents overwriting a file created during the run.
    with timing_path.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2)
        stream.write("\n")

    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_id")
    parser.add_argument("source_folder", type=Path)
    arguments = parser.parse_args()

    record = measure_map_timing(arguments.case_id, arguments.source_folder)

    print(
        f"{arguments.case_id}: {record['map_build_seconds']:.3f} seconds; "
        "saved a new timing and verified the existing map."
    )


if __name__ == "__main__":
    main()
