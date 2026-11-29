from pathlib import Path
import tempfile
import unittest

from cad_library_ci.config import ConfigError, full_selection, load_build, load_project
from cad_library_ci.items import PythonModule, select
from cad_library_ci.selection import changed_selection


class SelectionTests(unittest.TestCase):
    def test_stale_build_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "build.yml").write_text(
                "schema: 1\nbranch: issue/1\nmodules: [ci]\n"
                "library: false\nmodels: [box]\n"
                "api_probes: [configuration]\ntasks: [test]\n"
            )
            self.assertIsNone(load_build(repo, "issue/2"))
            plan = load_build(repo, "issue/1")
            self.assertEqual(plan.modules, ("ci",))
            self.assertEqual(plan.models, ("box",))
            self.assertEqual(plan.api_probes, ("configuration",))

    def test_library_tests_support_all_and_targeted_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            tests = repo / "cadlib" / "tests"
            (tests / "frontend").mkdir(parents=True)
            (tests / "test_import.py").write_text("import unittest\n")

            (repo / "build.yml").write_text(
                "schema: 1\nbranch: issue/1\nmodules: []\n"
                "library: true\nlibrary_tests: [frontend, test_import.py]\n"
                "models: []\napi_probes: []\ntasks: [test]\n"
            )
            plan = load_build(repo, "issue/1")
            self.assertEqual(
                plan.library_tests,
                ("frontend", "test_import.py"),
            )

            (repo / "build.yml").write_text(
                "schema: 1\nbranch: issue/1\nmodules: []\n"
                "library: true\nlibrary_tests: all\n"
                "models: []\napi_probes: []\ntasks: [test]\n"
            )
            self.assertIsNone(load_build(repo, "issue/1").library_tests)

    def test_library_tests_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "cadlib" / "tests").mkdir(parents=True)
            base = (
                "schema: 1\nbranch: issue/1\nmodules: []\n"
                "models: []\napi_probes: []\ntasks: [test]\n"
            )

            for extra, message in (
                ("library: false\nlibrary_tests: [frontend]\n", "requires library"),
                ("library: true\nlibrary_tests: []\n", "non-empty list"),
                ("library: true\nlibrary_tests: [../outside]\n", "remain inside"),
                ("library: true\nlibrary_tests: [missing]\n", "unknown library test"),
            ):
                (repo / "build.yml").write_text(base + extra)
                with self.subTest(extra=extra):
                    with self.assertRaisesRegex(ConfigError, message):
                        load_build(repo, "issue/1")

    def test_api_probes_default_to_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "build.yml").write_text(
                "schema: 1\nbranch: issue/1\nmodules: []\n"
                "library: false\nmodels: []\ntasks: [test]\n"
            )
            plan = load_build(repo, "issue/1")
            self.assertEqual(plan.api_probes, ())

    def test_full_selection_keeps_api_probes_off(self):
        self.assertEqual(full_selection("dev").api_probes, ())

    def test_project_loads_optional_qualification_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "ci.yml").write_text(
                "schema: 1\n"
                "branches:\n"
                "  stable: main\n"
                "  development: dev\n"
                "roots:\n"
                "  modules: modules\n"
                "  models: models\n"
                "  api_probes: api-probes\n"
                "  output: build\n"
                "qualification:\n"
                "  pull_requests:\n"
                "    docs_only:\n"
                "      prefixes: [docs/]\n"
                "      modules: [ci]\n"
                "  permanent:\n"
                "    reuse_pr_qualification:\n"
                "      branches: [dev, exp]\n"
            )
            project = load_project(repo)
            self.assertEqual(project.docs_only_prefixes, ("docs/",))
            self.assertEqual(project.docs_only_modules, ("ci",))
            self.assertEqual(project.reuse_pr_branches, ("dev", "exp"))

    def test_reuse_policy_rejects_non_permanent_branch(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "ci.yml").write_text(
                "schema: 1\n"
                "branches:\n"
                "  stable: main\n"
                "  development: dev\n"
                "roots:\n"
                "  modules: modules\n"
                "  models: models\n"
                "  api_probes: api-probes\n"
                "  output: build\n"
                "qualification:\n"
                "  permanent:\n"
                "    reuse_pr_qualification:\n"
                "      branches: [issue/nope]\n"
            )
            with self.assertRaisesRegex(ConfigError, "permanent source branches"):
                load_project(repo)

    def test_impact(self):
        modules = (
            PythonModule("ci", Path("modules/ci"), "full", ("modules/ci/**",)),
            PythonModule("pages", Path("modules/pages"), "self", ("site/**",)),
        )
        self.assertEqual(
            changed_selection(
                branch="dev", paths=("site/a",), modules=modules
            ).modules,
            ("pages",),
        )
        self.assertIsNone(
            changed_selection(
                branch="dev", paths=("modules/ci/a",), modules=modules
            ).modules
        )
        self.assertIsNone(
            changed_selection(
                branch="dev", paths=("ci.yml",), modules=modules
            ).modules
        )
        self.assertEqual(
            changed_selection(
                branch="dev", paths=("docs/a",), modules=modules
            ).modules,
            (),
        )
        with self.assertRaises(ConfigError):
            select(modules, ("missing",))


if __name__ == "__main__":
    unittest.main()
