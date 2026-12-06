import unittest

from src.maps.render_dependency_tree import render_tree


class RenderDependencyTreeTests(unittest.TestCase):
    def test_filenames_remain_literal_even_when_longer_than_a_terminal_line(self):
        filename = "[red]:star:" + "long_name_" * 15 + ".py"
        self.assertEqual(render_tree({filename: []}), f"./\n└── {filename}\n")

    def test_folder_view_shows_direct_imports_relative_to_each_file(self):
        dependencies = {
            "astropy/modeling/core.py": ["astropy/modeling/separable.py"],
            "astropy/modeling/separable.py": ["astropy/modeling/core.py", "astropy/units/core.py"],
            "astropy/units/core.py": [],
        }
        self.assertEqual(
            render_tree(dependencies, "astropy/modeling", full=True),
            "astropy/modeling/\n"
            "├── core.py → imports separable.py\n"
            "└── separable.py → imports core.py, ../units/core.py\n",
        )

    def test_compact_view_limits_files_imports_and_depth(self):
        dependencies = {
            "a.py": ["b.py", "c.py", "d.py", "z.py"],
            "b.py": ["a.py", "z.py"],
            "c.py": [],
            "d.py": [],
            "z.py": [],
            "one/two/three/deep.py": [],
        }
        expected = (
            "./\n"
            "├── one/\n"
            "│   └── two/\n"
            "│       └── …\n"
            "├── a.py → imports b.py, c.py, d.py, …\n"
            "├── b.py → imports a.py, z.py\n"
            "├── z.py\n"
            "└── …\n"
        )
        self.assertEqual(render_tree(dependencies), expected)
        self.assertEqual(render_tree(dict(reversed(dependencies.items()))), expected)
