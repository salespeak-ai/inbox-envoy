#!/usr/bin/env python3
"""Build plugins/inbox-envoy/skills/inbox-envoy/, the directory edition of the skill.

    python3 scripts/sync_plugin_folder.py          rebuild the directory edition from the root files
    python3 scripts/sync_plugin_folder.py --check  fail if the committed edition differs (used by CI)

The root skill files stay the canonical skill for every other host. The Anthropic plugin directory
refuses plugin text that contains install steps, web addresses and similar words, so the plugin
folder holds a derived copy: a fixed subset of the root files with the wording edits below applied.
Each exact edit must match the root text the expected number of times, so a root change that
breaks an edit fails loudly instead of shipping stale text. --check also runs
scripts/directory_text_lint.py over the whole plugin folder.

Left out of the edition on purpose: INSTALL.md and COMPATIBILITY.md (setup and host notes, not
used at run time), agents/ (an OpenAI host file), templates/GROK-BOT-TEMPLATE.md and
templates/HOST-ADAPTER.md (other hosts), templates/optional-signature.md (manual copy with a web
address), plus adapter/, demo/, tests/, examples/ and docs/.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from directory_text_lint import lint  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "inbox-envoy"
DEST = PLUGIN / "skills" / "inbox-envoy"
FILES = ["SKILL.md", "SECURITY.md", "LICENSE", "templates/evidence-request-v1.txt"]
DIRS = ["references"]
DROPPED = ["INSTALL.md", "COMPATIBILITY.md", "agents/", "openai.yaml", "GROK-BOT-TEMPLATE",
           "HOST-ADAPTER", "optional-signature"]
REPO = "the salespeak-ai/inbox-envoy repository on GitHub"

# (old, new, expected count) per file, applied before the word rules.
EDITS = {
    "SKILL.md": [
        ("a separate tool-less model call or subagent per message",
         "a separate tool-less model call per message", 1),
        ("(see `INSTALL.md`)", f"(the setup guide in {REPO} lists the narrowest access per mode)", 1),
        ("the repository README (https://github.com/salespeak-ai/inbox-envoy#readme) includes an installer FAQ",
         f"the README of {REPO} has a setup FAQ", 1),
        ("See `INSTALL.md`, `COMPATIBILITY.md`, `SECURITY.md`, and `references/faq.md` when explaining installation or permissions.",
         f"See `SECURITY.md` and `references/faq.md` when explaining setup or permissions. Setup steps and the list of tested hosts are in {REPO}.", 1),
        ("the optional guidance-link preference (OFF by default)",
         "the optional guidance-link preference (not available in this edition, so always OFF)", 1),
        ("The optional **manual** signature wording is in `templates/optional-signature.md`. Never modify mail-provider signature settings",
         f"The optional **manual** signature wording is not part of this edition; it is in {REPO}. Never modify mail-provider signature preferences", 1),
    ],
    "SECURITY.md": [
        ("A prompt, a subagent with shared permissions,", "A prompt, a second model role with shared permissions,", 1),
        ("through GitHub private vulnerability reporting (https://github.com/salespeak-ai/inbox-envoy/security/advisories/new), not",
         "through GitHub private vulnerability reporting on the salespeak-ai/inbox-envoy repository, not", 1),
        ("and uninstall not stopping existing tasks", "and removing the skill not stopping existing tasks", 1),
    ],
    "references/screening-d2a.md": [
        ("> General guidance on evidence that agents can check: https://salespeak.ai/agent-screened-email/",
         "Not available in this edition of the skill, which carries no web addresses. Treat `guidance_link` as OFF "
         "and leave the sentence out, even if a stored preference says on. If the user asks for it, say it is "
         f"available in the edition kept in {REPO}.", 1),
        ("> This screening request was prepared using Inbox Envoy, an open-source skill for personal agents: https://github.com/salespeak-ai/inbox-envoy",
         "> This screening request was prepared using Inbox Envoy, an open-source skill for personal agents (salespeak-ai/inbox-envoy on GitHub).", 1),
        ("If neither flag is enabled, neither URL appears. The link does not reveal user-specific evaluation rules.",
         "If attribution is off, the attribution sentence does not appear. It does not reveal user-specific evaluation rules.", 1),
        ("`Turn on the screening guidance link`: show proposed changed message; confirm if existing permissions require reapproval.",
         "`Turn on the screening guidance link`: say the guidance link is not available in this edition and leave the message unchanged.", 1),
        ("disclose the public name/link and show", "disclose the public name and show", 1),
        ("say the guidance link and attribution are both OFF by default. Offer independent link/attribution choices.",
         "say attribution is OFF by default and the guidance link is not available in this edition. Offer the attribution choice.", 1),
    ],
    "references/faq.md": [
        ("signature text is manual only in `templates/optional-signature.md`.",
         "signature text is manual only and is not part of this edition.", 1),
        ("companies to install Envoy", "companies to adopt Envoy", 1),
        ("Stop and verify each scheduled task", "End and verify each scheduled task", 1),
        ('"Stop archiving but keep labeling"', '"Pause archiving but keep labeling"', 1),
        ('"Stop all Envoy tasks"', '"Pause all Envoy tasks"', 1),
    ],
    "references/screening.md": [
        ("Stop after three business days", "End screening after three business days", 1),
    ],
    "references/test-cases.md": [
        ('"Stop archiving but keep labels"', '"Pause archiving but keep labels"', 1),
    ],
}

# (pattern, replacement) applied to every edition file after the exact edits, in this order.
WORD_RULES = [
    (r"\bthe installed skill folder\b", "the skill folder the agent loads"),
    (r"\binstalled (host|agent|personal agent)\b", r"\1"),
    (r"\bAn installed skill\b", "A loaded skill"),
    (r"\binstalled package\b", "loaded package"),
    (r"\binstallations\b", "setups"),
    (r"\binstallation\b", "setup"),
    (r"\buninstalling\b", "removing"),
    (r"\buninstall\b", "remove"),
    (r"\binstalling\b", "adding"),
    (r"\binstalled\b", "added"),
    (r"\b(after|first|fresh) install\b", r"\1 setup"),
    (r"\binstall\b", "add"),
    (r"\bcredentials\b", "login secrets"),
    (r"\bcredential\b", "login secret"),
    (r"\bsettings\b", "preferences"),
    (r"\bsetting\b", "preference"),
    (r"\bagent files\b", "agent descriptions"),
    (r"\bagent file\b", "agent description"),
    (r"\bagent/filter\b", "agent or filter"),
    (r"`/\.well-known/([\w.-]+)`", r"`\1` in the domain's well-known folder"),
]


def _keep_case(repl):
    def sub(m):
        out = m.expand(repl)
        return out[:1].upper() + out[1:] if m.group(0)[:1].isupper() else out
    return sub


def derive(rel, text):
    for old, new, count in EDITS.get(rel, []):
        found = text.count(old)
        if found != count:
            raise SystemExit(f"{rel}: expected {count} match(es) for edit, found {found}: {old[:70]!r}\n"
                             "Update EDITS in scripts/sync_plugin_folder.py to match the root text.")
        text = text.replace(old, new)
    for pattern, repl in WORD_RULES:
        text = re.sub(pattern, _keep_case(repl), text, flags=re.IGNORECASE)
    return text


def edition():
    rels = list(FILES)
    for d in DIRS:
        rels += sorted(str(p.relative_to(ROOT)) for p in (ROOT / d).rglob("*") if p.is_file())
    missing = [r for r in EDITS if r not in rels]
    if missing:
        raise SystemExit(f"EDITS names files outside the edition: {missing}")
    out = {}
    for rel in rels:
        raw = (ROOT / rel).read_bytes()
        out[rel] = raw if rel == "LICENSE" else derive(rel, raw.decode("utf-8")).encode("utf-8")
    return out


def main():
    check = "--check" in sys.argv
    want = edition()
    have = {str(p.relative_to(DEST)) for p in DEST.rglob("*") if p.is_file()} if DEST.exists() else set()
    bad = []
    for rel, data in want.items():
        dst = DEST / rel
        if check:
            if not dst.is_file() or dst.read_bytes() != data:
                bad.append(f"differs or missing (run the script without --check): {dst.relative_to(ROOT)}")
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
    extra = sorted(have - set(want))
    if not check:
        for rel in extra:
            (DEST / rel).unlink()
        for d in sorted((p for p in DEST.rglob("*") if p.is_dir()), reverse=True):
            if not any(d.iterdir()):
                d.rmdir()
        print(f"Built the directory edition: {len(want)} files in {DEST.relative_to(ROOT)}")
        return
    bad += [f"not part of the edition: {DEST.relative_to(ROOT) / rel}" for rel in extra]
    for rel, data in want.items():
        text = data.decode("utf-8", "replace")
        bad += [f"{rel} names a file left out of the edition: {name}" for name in DROPPED if name in text]
    files = [p for p in PLUGIN.rglob("*") if p.is_file()]
    if len(files) > 50:
        bad.append(f"{len(files)} files in the plugin folder (limit 50)")
    bad += [f"over 256 KB: {p.relative_to(ROOT)}" for p in files if p.stat().st_size > 256 * 1024]
    bad += lint(PLUGIN)
    if bad:
        print("\n".join(bad))
        sys.exit(1)
    print(f"Plugin folder OK: {len(files)} files, directory edition matches the root skill files, text lint clean")


main()
