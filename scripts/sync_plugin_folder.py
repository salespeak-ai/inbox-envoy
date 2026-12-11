#!/usr/bin/env python3
"""Keep plugins/inbox-envoy/skills/inbox-envoy/ identical to the skill files at the repository root.

    python scripts/sync_plugin_folder.py          copy the root files into the plugin folder
    python scripts/sync_plugin_folder.py --check  fail if the copy has drifted (used by CI)

The plugin folder holds only the skill itself: SKILL.md, references/, templates/, agents/ and the
four root documents SKILL.md tells the agent to read. It leaves out adapter/, demo/, tests/,
examples/, docs/ and the demo GIF on purpose.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "plugins" / "inbox-envoy" / "skills" / "inbox-envoy"
FILES = ["SKILL.md", "SECURITY.md", "INSTALL.md", "COMPATIBILITY.md", "LICENSE"]
DIRS = ["references", "templates", "agents"]


def expected():
    out = [Path(f) for f in FILES]
    for d in DIRS:
        out += sorted(p.relative_to(ROOT) for p in (ROOT / d).rglob("*") if p.is_file())
    return out


def main():
    check = "--check" in sys.argv
    want = expected()
    bad = []
    for rel in want:
        src, dst = ROOT / rel, DEST / rel
        if check:
            if not dst.is_file() or dst.read_bytes() != src.read_bytes():
                bad.append(f"differs or missing: {dst.relative_to(ROOT)}")
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    have = {p.relative_to(DEST) for p in DEST.rglob("*") if p.is_file()} if DEST.exists() else set()
    extra = have - set(want)
    bad += [f"not in the root skill files: {DEST.relative_to(ROOT) / p}" for p in sorted(extra)]
    if check:
        files = [p for p in DEST.rglob("*") if p.is_file()]
        if len(files) > 50:
            bad.append(f"{len(files)} files in the plugin skill folder (limit 50)")
        bad += [f"over 256 KB: {p.relative_to(ROOT)}" for p in files if p.stat().st_size > 256 * 1024]
        if bad:
            print("\n".join(bad))
            sys.exit(1)
        print(f"Plugin skill folder OK: {len(files)} files, identical to the root skill files")
    else:
        for p in sorted(extra):
            (DEST / p).unlink()
        print(f"Synced {len(want)} files into {DEST.relative_to(ROOT)}")


main()
