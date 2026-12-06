import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.maps.build_dependencies import build_dependency_map, main


class BuildDependencyMapTests(unittest.TestCase):
    
    def test_separable_depends_on_core(self):
        """The import from .core in separable.py points to core.py in the same package."""

        source = "astropy/modeling/separable.py"
        target = "astropy/modeling/core.py"

        core_import = {
            "kind": "from",
            "module": "core",
            "relative_level": 1,
            "names": [
                {"name": "Model", "alias": None},
                {"name": "ModelDefinitionError", "alias": None},
                {"name": "CompoundModel", "alias": None},
            ],
        }
        files = [
            {"path": source, "imports": [core_import]},
            {"path": target, "imports": []},
        ]

        dependencies = build_dependency_map(files)

        self.assertEqual(dependencies[source], [target])

    def test_cli_builds_map_for_supplied_case_in_a_new_directory(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory)
            structure = folder / "structure.json"
            output = folder / "example__project-2/maps/dependencies.json"
            structure.write_text(json.dumps({"files": [
                {"path": "caller.py", "imports": [{
                    "kind": "import", "names": [{"name": "helper", "alias": None}],
                }]},
                {"path": "helper.py", "imports": []},
            ]}))
            with patch("sys.argv", ["src.maps.build_dependencies", str(structure), str(output)]):
                main()
            self.assertEqual(json.loads(output.read_text()), {
                "caller.py": ["helper.py"], "helper.py": [],
            })
