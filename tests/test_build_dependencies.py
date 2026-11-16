import unittest

from build_dependencies import build_dependency_map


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
