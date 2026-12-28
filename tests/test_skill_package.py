"""Checks for scripts/build_skill_zip.py and the archive it builds."""
import re
import shutil
import sys
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_skill_zip as pkg  # noqa: E402

REPOSITORY_ONLY = (
    "adapter/README.md", "adapter/questioner.py", "adapter/sender_check.py",
    "demo/Dockerfile", "demo/compose.yaml", "demo/config.json", "demo/input.json",
    "demo/seller.py", "demo/smoke_local.py",
    "tests/ACCEPTANCE.md", "tests/test_d2a_package.py", "tests/test_questioner.py",
    "docs/maintainers/IMPLEMENTATION-PACKETS.md", "docs/maintainers/RELEASE-CHECKLIST.md",
    "docs/maintainers/REPO-PUBLISH.md",
)


class SkillPackageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.zip = self.tmp / "skill.zip"
        pkg.build(self.zip)

    def names(self):
        with zipfile.ZipFile(self.zip) as z:
            return set(z.namelist())

    def with_entry(self, name, data=b"x"):
        out = self.tmp / "changed.zip"
        shutil.copy(self.zip, out)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # zipfile warns about the duplicate we add on purpose
            with zipfile.ZipFile(out, "a") as z:
                z.writestr(name, data)
        return out

    def rewritten(self, change):
        """Copy the archive through change(name, data), which returns new data or None to drop it."""
        out = self.tmp / "changed.zip"
        with zipfile.ZipFile(self.zip) as src, zipfile.ZipFile(out, "w") as dst:
            for info in src.infolist():
                data = change(info.filename, src.read(info))
                if data is not None:
                    dst.writestr(info, data)
        return out

    def assertRejected(self, archive, *fragments):
        with self.assertRaises(pkg.PackageError) as caught:
            pkg.check(archive)
        for fragment in fragments:
            self.assertIn(fragment, str(caught.exception))

    def test_build_excludes_repository_only_files(self):
        names = self.names()
        for rel in REPOSITORY_ONLY:
            self.assertNotIn("inbox-envoy/" + rel, names)
        for name in names:
            self.assertFalse(name[len("inbox-envoy/"):].startswith(pkg.FORBIDDEN), name)

    def test_build_contains_required_skill_files(self):
        names = self.names()
        references = pkg.expected_files()
        self.assertGreaterEqual(sum(r.startswith("references/") for r in references), 9)
        for rel in set(pkg.REQUIRED) | set(references):
            self.assertIn("inbox-envoy/" + rel, names)
        self.assertIn("inbox-envoy/templates/HOST-ADAPTER.md", names)
        self.assertEqual(pkg.check(self.zip), len(names))

    def test_check_rejects_reintroduced_adapter(self):
        for rel in ("adapter/questioner.py", "adapter/sender_check.py", "demo/seller.py"):
            with self.subTest(rel):
                name = "inbox-envoy/" + rel
                self.assertRejected(self.with_entry(name, (ROOT / rel).read_bytes()),
                                    "repository-only file bundled", name)

    def test_check_rejects_missing_required_file(self):
        archive = self.rewritten(lambda n, d: None if n == "inbox-envoy/SKILL.md" else d)
        self.assertRejected(archive, "missing file: inbox-envoy/SKILL.md")

    def test_check_rejects_unexpected_and_unsafe_entries(self):
        for name, message in (("inbox-envoy/NEW.md", "unexpected file"),
                              ("inbox-envoy/SKILL.md", "duplicate entry"),
                              ("inbox-envoy/../escape", "unsafe entry name"),
                              ("elsewhere/SKILL.md", "entry outside")):
            with self.subTest(name):
                self.assertRejected(self.with_entry(name), message, name)

    def test_check_rejects_modified_content(self):
        archive = self.rewritten(lambda n, d: d + b"\n" if n == "inbox-envoy/SECURITY.md" else d)
        self.assertRejected(archive, "content differs", "inbox-envoy/SECURITY.md")

    def test_check_rejects_unreadable_archive(self):
        bad = self.tmp / "bad.zip"
        bad.write_bytes(b"not a zip")
        self.assertRejected(bad, "cannot read archive")

    def test_failed_build_keeps_existing_output(self):
        before = self.zip.read_bytes()
        with self.assertRaises(pkg.PackageError):
            pkg.build(self.zip, root=self.tmp)  # not a git repository
        self.assertEqual(self.zip.read_bytes(), before)
        self.assertEqual([p.name for p in self.tmp.iterdir()], ["skill.zip"])

    def test_build_is_deterministic(self):
        other = self.tmp / "other.zip"
        pkg.build(other)
        self.assertEqual(self.zip.read_bytes(), other.read_bytes())

    def test_packaged_relative_links_resolve(self):
        with zipfile.ZipFile(self.zip) as z:
            z.extractall(self.tmp)
        skill = (self.tmp / "inbox-envoy").resolve()
        checked = 0
        for doc in skill.rglob("*.md"):
            for target in re.findall(r"\]\(<?([^)\s>]+)", doc.read_text(encoding="utf-8")):
                if re.match(r"[a-z][a-z0-9+.-]*:|#", target, re.IGNORECASE):
                    continue
                path = (doc.parent / target.split("#")[0]).resolve()
                self.assertTrue(path.exists() and path.is_relative_to(skill),
                                f"{doc.relative_to(skill)}: {target}")
                checked += 1
        self.assertGreater(checked, 0)

    def test_plugin_remains_without_adapters(self):
        folders = {p.name for p in (ROOT / "plugins" / "inbox-envoy").rglob("*") if p.is_dir()}
        self.assertFalse(folders & {"adapter", "demo"})


if __name__ == "__main__":
    unittest.main()
