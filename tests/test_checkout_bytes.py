"""Git checkout settings must not change pinned sources or generated files."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class CheckoutBytesTest(unittest.TestCase):
    def test_autocrlf_checkout_preserves_source_and_output_bytes(self):
        # Use the actual repository policy but no network, user identity, or full clone.
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            source, clone = base / "src", base / "clone"
            source.mkdir()
            attrs = base / "empty-attributes"
            attrs.touch()

            def git(*args, cwd=source):
                subprocess.run(["git", "-c", f"core.attributesFile={attrs}", *args], cwd=cwd,
                               check=True, capture_output=True, timeout=30)

            git("init")
            git("config", "core.autocrlf", "true")
            shutil.copyfile(ROOT / ".gitattributes", source / ".gitattributes")
            expected = {
                "upstream/pstack/SKILL.md": b"a\nb\n",
                "upstream/pstack/fixture.txt": b"a\r\nb\r\n",
                "skills/demo/SKILL.md": b"a\nb\n",
                "skills/demo/fixture.txt": b"a\r\nb\r\n",
                "assets/image.png": b"\x00\xa1\r\n",
                "tools/build.py": b"print('LF')\n",
                "docs/guide/01-setup.md": b"# Setup\n",
            }
            for rel, data in expected.items():
                f = source / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(data)
            git("add", ".")
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                "-c", "commit.gpgSign=false", "commit", "-m", "local fixture")
            git("clone", "--config", "core.autocrlf=true", "--no-hardlinks", str(source), str(clone),
                cwd=base)
            for rel, data in expected.items():
                with self.subTest(path=rel):
                    self.assertEqual((clone / rel).read_bytes(), data)

    def test_build_is_independent_of_host_text_defaults(self):
        # Run the real release check with an ASCII locale where available and
        # emulate Windows' newline translation for unspecified Path.write_text.
        driver = """
from pathlib import Path
import runpy, sys
original = Path.write_text
def host_write(self, data, encoding=None, errors=None, newline=None):
    return original(self, data, encoding=encoding, errors=errors,
                    newline="\\r\\n" if newline is None else newline)
Path.write_text = host_write
sys.path.insert(0, "tools")
sys.argv = ["tools/build.py", "--check"]
runpy.run_path("tools/build.py", run_name="__main__")
"""
        result = subprocess.run([sys.executable, "-X", "utf8=0", "-c", driver],
                                cwd=ROOT, env={**os.environ, "LC_ALL": "C", "PYTHONCOERCECLOCALE": "0"},
                                capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", errors="replace"))
