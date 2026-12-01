"""Scope integration tests use a real, isolated Git repository."""

import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "scope_validation", Path(__file__).resolve().parents[1] / "scripts/validate_scope.py"
)
scope = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scope)


class ScopeIntegrationTests(unittest.TestCase):
    def test_real_commit_reports_owned_and_unowned_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            def git(*args):
                return (
                    subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.DEVNULL)
                    .decode()
                    .strip()
                )

            git("init", "-q")
            git("config", "user.name", "Scope Test")
            git("config", "user.email", "scope@example.invalid")
            (root / "owned").mkdir()
            (root / "owned/a.py").write_text("value = 1\n")
            git("add", ".")
            git("commit", "-qm", "base")
            base = git("rev-parse", "HEAD")
            (root / "owned/a.py").write_text("value = 2\n")
            (root / "unowned.py").write_text("value = 3\n")
            git("add", ".")
            git("commit", "-qm", "candidate")
            registry = root / "registry.json"
            registry.write_text(json.dumps({"tasks": [{"id": "A001", "scope": ["owned"]}]}))
            result = scope.inspect(root, "A001", base, "HEAD", registry)
            self.assertFalse(result["passed"])
            self.assertEqual(result["scope_violations"], ["unowned.py"])
            self.assertIn("owned/a.py", result["changed_files"])

    def test_rejects_traversal_and_unsafe_ref_arguments(self):
        with self.assertRaises(ValueError):
            scope.permitted("../outside", ["**"])
        with self.assertRaises(ValueError):
            scope.permitted("valid.py", ["../outside"])
        with self.assertRaises(ValueError):
            scope.resolve_commit(Path.cwd(), "--help")
        self.assertTrue(scope.permitted("docs/guide.md", ["docs/*.md"]))
        self.assertFalse(scope.permitted("docs-extra/guide.md", ["docs"]))


if __name__ == "__main__":
    unittest.main()
