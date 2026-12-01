"""Check the installable Python artifact, dependency profiles and optional ML boundary."""

import email
import importlib.util
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text())


class DependencyProfileTests(unittest.TestCase):
    def test_torch_remains_optional(self):
        self.assertFalse(any("torch" in item for item in PROJECT["project"]["dependencies"]))
        self.assertTrue(
            any("torch" in item for item in PROJECT["project"]["optional-dependencies"]["train"])
        )
        cpu_profile = (ROOT / "requirements/torch-cpu.txt").read_text()
        self.assertIn("--index-url https://download.pytorch.org/whl/cpu", cpu_profile)
        self.assertRegex(cpu_profile, r"(?m)^torch==[\d.]+\+cpu$")

    def test_profiles_pin_exact_versions_and_existing_includes(self):
        for path in sorted((ROOT / "requirements").glob("*.txt")):
            with self.subTest(profile=path.name):
                for line in path.read_text().splitlines():
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if line.startswith("-r "):
                        self.assertTrue((path.parent / line[3:]).is_file())
                    elif line.startswith("--index-url "):
                        self.assertEqual(line, "--index-url https://download.pytorch.org/whl/cpu")
                    else:
                        self.assertRegex(line, r"^[A-Za-z0-9_.-]+==[A-Za-z0-9_.+-]+$")


@unittest.skipUnless(
    importlib.util.find_spec("build"), "install requirements/build.txt for packaging"
)
class DistributionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="repixel-package-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.directory = Path(cls.temporary.name)
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "build",
                "--no-isolation",
                "--outdir",
                str(cls.directory),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if completed.returncode:
            raise AssertionError(completed.stdout + completed.stderr)
        cls.wheel = next(cls.directory.glob("*.whl"))
        cls.sdist = next(cls.directory.glob("*.tar.gz"))

    def test_wheel_has_metadata_and_no_repository_internal_state(self):
        with zipfile.ZipFile(self.wheel) as archive:
            names = archive.namelist()
            self.assertIn("repixel/__init__.py", names)
            self.assertTrue(any(name.endswith("/licenses/LICENSE") for name in names))
            self.assertFalse(
                any(name.startswith((".agents/", "tests/", ".git/")) for name in names)
            )
            self.assertFalse(any(name.endswith((".pt", ".pth", ".onnx")) for name in names))
            metadata_path = next(name for name in names if name.endswith(".dist-info/METADATA"))
            metadata = email.message_from_bytes(archive.read(metadata_path))
            self.assertEqual(metadata["Name"], "repixel")
            self.assertEqual(metadata["Version"], PROJECT["project"]["version"])
            self.assertEqual(metadata["Requires-Python"], ">=3.12")
            self.assertEqual(metadata["License-Expression"], "Apache-2.0")
            torch_requirements = [
                line for line in metadata.get_all("Requires-Dist", []) if line.startswith("torch")
            ]
            self.assertTrue(torch_requirements)
            self.assertTrue(
                all(re.search(r"extra == [\"\']train[\"\']", line) for line in torch_requirements)
            )

    def test_source_archive_includes_the_build_inputs(self):
        with tarfile.open(self.sdist, "r:gz") as archive:
            names = {name.partition("/")[2] for name in archive.getnames()}
            self.assertTrue({"pyproject.toml", "LICENSE", "src/repixel/__init__.py"} <= names)

    def test_wheel_imports_after_install_without_resolving_dependencies(self):
        target = self.directory / "installed"
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--no-index",
                "--no-deps",
                "--no-compile",
                "--target",
                str(target),
                str(self.wheel),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        script = (
            f"import sys; sys.path.insert(0, {str(target)!r}); "
            "import repixel; print(repixel.__version__); print(repixel.__file__)"
        )
        imported = subprocess.run(
            [sys.executable, "-I", "-c", script],
            cwd=self.directory,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(imported.returncode, 0, imported.stderr)
        version, module_path = imported.stdout.strip().splitlines()
        self.assertEqual(version, PROJECT["project"]["version"])
        self.assertTrue(Path(module_path).is_relative_to(target))


if __name__ == "__main__":
    unittest.main()
