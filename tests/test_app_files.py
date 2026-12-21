"""Offline checks for unpacking the APP_FILES secret into an app folder."""
import base64
import io
import os
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def archive(files):
    packed = io.BytesIO()
    with tarfile.open(fileobj=packed, mode="w:gz") as tar:
        for name, content in files.items():
            member = tarfile.TarInfo(name)
            member.size = len(content)
            tar.addfile(member, io.BytesIO(content))
    return base64.b64encode(packed.getvalue()).decode("ascii")


class AppFiles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = Path(tmp.name) / "app folder"
        self.app.mkdir()

    def unpack(self, secret):
        return subprocess.run(["bash", str(ROOT / "scripts/build/app-files.sh"), str(self.app)],
                              env=dict(os.environ, APP_FILES=secret), capture_output=True, text=True)

    def test_unpacks_relative_files(self):
        files = {"app/google-services.json": b'{"test":true}\n',
                 "secrets.properties": b"key=test\n"}
        out = self.unpack(archive(files))
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual(out.stdout + out.stderr, "")
        for name, content in files.items():
            self.assertEqual((self.app / name).read_bytes(), content)

    def test_empty_does_nothing(self):
        out = self.unpack("")
        self.assertEqual(out.returncode, 0)
        self.assertEqual(out.stdout + out.stderr, "")
        self.assertEqual(list(self.app.iterdir()), [])

    def test_refuses_parent_and_absolute_paths(self):
        for path in ("../x", "/etc/x"):
            with self.subTest(path=path):
                out = self.unpack(archive({"safe.txt": b"safe", path: b"bad"}))
                self.assertNotEqual(out.returncode, 0)
                self.assertIn("::error::APP_FILES has a path outside the app folder", out.stdout + out.stderr)
                self.assertEqual(list(self.app.iterdir()), [])

    def test_refuses_link_members(self):
        packed = io.BytesIO()
        with tarfile.open(fileobj=packed, mode="w:gz") as tar:
            link = tarfile.TarInfo("conf")
            link.type, link.linkname = tarfile.SYMTYPE, "/etc"
            tar.addfile(link)
        out = self.unpack(base64.b64encode(packed.getvalue()).decode("ascii"))
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("::error::APP_FILES has a path outside the app folder", out.stdout + out.stderr)
        self.assertEqual(list(self.app.iterdir()), [])

    def test_refuses_an_app_folder_reached_through_a_link_or_parent(self):
        work = self.app.parent
        outside = work / "outside"
        outside.mkdir()
        (work / "src").mkdir()
        (work / "src/app").symlink_to(outside)
        for app in ("src/app", "src/../outside"):
            with self.subTest(app=app):
                out = subprocess.run(["bash", str(ROOT / "scripts/build/app-files.sh"), app], cwd=work,
                                     env=dict(os.environ, APP_FILES=archive({"x.json": b"{}"})),
                                     capture_output=True, text=True)
                self.assertNotEqual(out.returncode, 0)
                self.assertIn("::error::APP_FILES has a path outside the app folder", out.stdout + out.stderr)
                self.assertEqual(list(outside.iterdir()), [])

    def test_bad_base64_fails_without_printing_it(self):
        invalid = "broken-base64-secret!"
        out = self.unpack(invalid)
        self.assertNotEqual(out.returncode, 0)
        self.assertNotIn(invalid, out.stdout + out.stderr)
        self.assertIn("::error::APP_FILES is not a base64 tar.gz", out.stdout + out.stderr)


if __name__ == "__main__":
    unittest.main()
