#!/usr/bin/env python3
"""Build and check skill.zip, the portable release archive.

    python3 scripts/build_skill_zip.py --out dist/skill.zip     build, verify, then write the archive
    python3 scripts/build_skill_zip.py --check dist/skill.zip   verify an existing archive (used by CI)

The archive holds one folder, inbox-envoy/, built from the allowlist below. Only files tracked by
git can enter it, so stray local copies never ship. A new top-level file stays out until it is
added to ROOT_FILES or PATTERNS. The adapters, demo, tests, practice inbox (with its answer key)
and maintainer docs stay in the repository.

Entries are sorted, uncompressed and carry a fixed timestamp, so the same source files give the
same SHA-256 on any machine.
"""
import argparse
import hashlib
import os
import stat
import subprocess
import sys
import tempfile
import zipfile
from fnmatch import fnmatchcase
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREFIX = "inbox-envoy/"
ROOT_FILES = ("SKILL.md", "README.md", "LICENSE", "SECURITY.md", "PRIVACY.md", "INSTALL.md",
              "COMPATIBILITY.md", "CHANGELOG.md", "agents/openai.yaml")
PATTERNS = (("references", "*.md"), ("templates", "*"))
REQUIRED = ROOT_FILES + ("references/agent-exchange.md", "references/faq.md",
                         "references/opportunity-research.md")
FORBIDDEN = ("adapter/", "demo/", "tests/", "examples/", "docs/", "scripts/", "plugins/",
             ".git/", ".github/", ".claude-plugin/")
TIMESTAMP = (1980, 1, 1, 0, 0, 0)


class PackageError(Exception):
    """One or more problems with the source files or the archive, one per line."""


def allowed(rel):
    folder, _, name = rel.rpartition("/")
    return rel in ROOT_FILES or any(folder == d and fnmatchcase(name, p) for d, p in PATTERNS)


def expected_files(root=ROOT):
    """Map each packaged path to (bytes, permission bits), from the tracked files under root."""
    root = Path(root)
    try:
        listing = subprocess.run(["git", "ls-files", "-s", "-z"], cwd=root, check=True,
                                 capture_output=True, text=True, encoding="utf-8").stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        raise PackageError(f"cannot list tracked files with git in {root}: {exc}") from exc
    out, bad = {}, []
    for record in filter(None, listing.split("\0")):
        meta, rel = record.split("\t", 1)
        if not allowed(rel):
            continue
        path = root / rel
        if meta.startswith("120000") or path.is_symlink() or path.parent.is_symlink():
            bad.append(f"symlink not allowed: {rel}")
        elif not path.is_file():
            bad.append(f"tracked file missing from the working tree: {rel}")
        else:
            out[rel] = (path.read_bytes(), 0o755 if meta.startswith("100755") else 0o644)
    bad += [f"required file missing: {rel}" for rel in REQUIRED if rel not in out]
    if bad:
        raise PackageError("\n".join(bad))
    return out


def find_problems(archive, expected):
    """Return every problem with the archive, each naming the offending entry."""
    try:
        with zipfile.ZipFile(archive) as z:
            return _entry_problems(z, expected)
    except (OSError, zipfile.BadZipFile) as exc:
        return [f"cannot read archive: {exc}"]


def _entry_problems(z, expected):
    corrupt = z.testzip()
    if corrupt is not None:
        return [f"corrupt entry: {corrupt}"]
    bad, seen = [], set()
    for info in z.infolist():
        name = info.filename
        if name in seen:
            bad.append(f"duplicate entry: {name}")
            continue
        seen.add(name)
        # orig_filename keeps characters that zipfile normalizes away in filename.
        if "\\" in info.orig_filename or "\0" in info.orig_filename or ".." in name.split("/"):
            bad.append(f"unsafe entry name: {info.orig_filename!r}")
            continue
        if not name.startswith(PREFIX):
            bad.append(f"entry outside {PREFIX}: {name}")
            continue
        rel = name[len(PREFIX):]
        if rel.startswith(FORBIDDEN):
            bad.append(f"repository-only file bundled: {name}")
            continue
        if stat.S_ISLNK(info.external_attr >> 16):
            bad.append(f"symlink not allowed: {name}")
            continue
        if name.endswith("/"):
            continue
        if rel not in expected:
            bad.append(f"unexpected file: {name}")
        elif z.read(info) != expected[rel][0]:
            bad.append(f"content differs from the source file: {name}")
    bad += [f"missing file: {PREFIX}{rel}" for rel in sorted(expected) if PREFIX + rel not in seen]
    return bad


def check(archive, root=ROOT):
    expected = expected_files(root)
    bad = find_problems(archive, expected)
    if bad:
        raise PackageError("\n".join(bad))
    return len(expected)


def build(out, root=ROOT):
    """Write the archive to a temporary file, verify it, then move it into place."""
    expected = expected_files(root)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=out.parent, prefix=out.name + ".", suffix=".tmp")
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED) as z:
            for rel, (data, mode) in sorted(expected.items()):
                info = zipfile.ZipInfo(PREFIX + rel, TIMESTAMP)
                info.create_system = 3  # Unix, so the permission bits below apply everywhere
                info.external_attr = (stat.S_IFREG | mode) << 16
                z.writestr(info, data)
        bad = find_problems(tmp, expected)
        if bad:
            raise PackageError("\n".join(bad))
        os.chmod(tmp, 0o644)
        os.replace(tmp, out)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return len(expected)


def uncommitted(root=ROOT):
    """Packaged files whose content differs from HEAD."""
    done = subprocess.run(["git", "diff", "--name-only", "-z", "HEAD"], cwd=root,
                          capture_output=True, text=True, encoding="utf-8")
    return [rel for rel in done.stdout.split("\0") if rel and allowed(rel)]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build or check the portable skill archive.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", metavar="ZIP", help="build and verify the archive at this path")
    group.add_argument("--check", metavar="ZIP", help="verify an existing archive")
    args = parser.parse_args(argv)
    target = args.out or args.check
    try:
        count = build(target) if args.out else check(target)
    except PackageError as exc:
        print(exc, file=sys.stderr)
        return 1
    for rel in uncommitted():
        print(f"warning: {rel} has uncommitted changes; do not release this archive", file=sys.stderr)
    digest = hashlib.sha256(Path(target).read_bytes()).hexdigest()
    print(f"{'Built' if args.out else 'Archive OK:'} {target}: {count} files\nSHA-256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
