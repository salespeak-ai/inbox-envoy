#!/usr/bin/env python3
"""Strict word-match lint for the Claude directory edition of Inbox Envoy (plugins/inbox-envoy).

The Anthropic plugin directory refuses plugins whose text contains commands or web addresses. Its
check matches words, flags harmless text, and twice refused text that an earlier, looser version of
this lint allowed. So this lint is deliberately much stricter than the check is known to be:

- any name.ext token (faq.md, x.json, gmail.modify, e.g.) reads as a domain or file name
- any markdown link, including relative links between files, and any slash path or a/b pair
- the words http, https, url, www, and anything with :// or an @ between word characters
- download words (download, fetch, curl, wget, clone, pull) and install words
- in README.md also setup, set up, uninstall and steps to add, enable or load the plugin
- settings, credentials, tokens, secrets, passwords, API keys, config files, hooks, hook names
- agent files, subagents, and sentences that start, run, launch, spawn or invoke an agent or model
- $ and ${, HTML entities and comments, CLI options, fenced code blocks, backticked commands
- email next to address, configuration and auth words, API, angle-bracket placeholders
- plugin.json: only name, version, description, author name and license; no link fields, no
  keywords, and no web, link, email, domain, download or agent words in its strings
- SKILL.md: the word agent in any form (say assistant), because the directory flags "agents"
- README.md: also plugin, Claude, package, folder, edition, sync, script, manifest and add words

    python3 scripts/directory_text_lint.py [folder]      default: plugins/inbox-envoy
    python3 scripts/directory_text_lint.py --summary [folder]

Prints file:line: category: match for each hit and exits 1, or prints OK and exits 0.
Skipped: images and LICENSE files. No link field is allowed in plugin.json.
"""
import re
import sys
from collections import Counter
from pathlib import Path

I = re.IGNORECASE
WEB = "web address or link"
RULES = [
    (WEB, r"://|\bwww\b|\bhttps?\b|\burls?\b|well-known|\bdomain name\b", I),
    (WEB, r"(?<![\w.])[\w-]*[A-Za-z0-9_]\.[A-Za-z][A-Za-z0-9]{0,9}\b", 0),   # name.ext, e.g, gmail.modify
    (WEB, r"\]\(|\]\[|<https?:|<mailto:", I),                                 # any markdown link
    (WEB, r"\w/|/\w", 0),                                                     # slash path or a/b pair
    (WEB, r"\w@\w", 0),                                                       # email address shape
    ("download", r"\b(?:re)?(?:download|fetch|curl|wget|clone|pull)\w*\b|\bget the file\b|\bread the page at\b", I),
    ("install", r"\b(?:un|re)?install\w*\b", I),
    ("package manager", r"\b(?:npm|npx|pnpm|yarn|pip|pip3|pipx|uv|uvx|bun|bunx|deno|brew|homebrew|cargo"
                        r"|gem|apt|apt-get|yum|dnf|conda|poetry|composer|nuget|choco|winget|snap)\b", I),
    ("shell command", r"\b(?:bash|zsh|sh|sudo|chmod|chown|git|docker|kubectl|powershell|python3?|node|nodejs"
                      r"|ssh|scp|eval|exec|source|cd|ls|cat|echo|grep|rm|mkdir|export)\b(?=\s+[-~./$`])"
                      r"|^\s*\$ ", 0),
    ("variable", r"\$|<[^<>\n]+>", 0),
    ("email address", r"\be-?mails?\b(?:\W+\w+){0,4}?\W+addresse?s?\b|\baddress(?:es)?\b(?:\W+\w+){0,3}?\W+e-?mails?\b", I),
    ("settings or credentials", r"\bsettings?\b|\bpreferences? files?\b|\bconfig(?:uration)? files?\b"
                                r"|\bcredentials?\b|\btokens?\b|\bsecrets?\b|\bapi[ -]?keys?\b|\bpasswords?\b"
                                r"|\bkeychain\b|\bskill state\b|\bstate files?\b|\bdotfiles?\b"
                                r"|\bconfigur\w*|\bauth\b|\bapis?\b", I),
    ("hook", r"\b\w*hooks?\b", I),
    ("hook", r"\b(?:SessionStart|SessionEnd|PreToolUse|PostToolUse|UserPromptSubmit|Notification"
             r"|SubagentStop|PreCompact|PostCompact|Stop)\b", 0),
    ("agent file or starts an agent", r"\bagent files?\b|\bsub-?agents?\b|\bspawn\w*|\binvo(?:ke|kes|king|cation)\w*"
                                      r"|\bmodel calls?\b|\banother agent\b|\bagent-to-agent\b|\bcompany[- ]agents?\b"
                                      r"|\b(?:start|starts|starting|launch\w*|run|runs|running|initiat\w*|open|opens|boot\w*)"
                                      r"\s+(?:\w+\s+){0,3}(?:agents?|assistants?|models?|classifiers?|questioners?|roles?|sessions?)\b", I),
    ("CLI option", r"(?<![\w-])--[a-zA-Z]", 0),
    ("character code or HTML comment", r"&#?\w+;|<!--|-->", 0),
    ("code block", r"^\s*(?:```|~~~)", 0),
    ("backticked command", r"`[^`\n]*?(?:\s-{1,2}\w|\$|\bsudo\b|\bnpx?\b|\bpython3?\b|\bgit\b|\bcurl\b)[^`\n]*?`", 0),
]
SKILL_RULES = [
    ("agent word in SKILL.md", r"\bagents?\b", I),
]
README_RULES = [
    ("README host or packaging word", r"\bplugins?\b|\bclaude\b|\bpackag\w*|\bfolders?\b|\beditions?\b|\bsync\w*"
                                      r"|\bscripts?\b|\bmanifest\b|\badd(?:s|ed|ing)?\b|\bload\w*|\benabl\w*"
                                      r"|\bhost-specific\b|\bcontinuous integration\b|\bgenerated\b", I),
    ("install (README)", r"\bset[- ]?up\b|\bsetups?\b|\bgetting started\b|\bhow to get\b|\bmarketplace\b"
                         r"|\b(?:add|enable|load|activate)\s+(?:the|this)\s+(?:plugin|skill)\b|^\s*\d+\.\s", I),
]
COMPILED = [(n, re.compile(rx, f | re.MULTILINE)) for n, rx, f in RULES]
SKILL_COMPILED = [(n, re.compile(rx, f | re.MULTILINE)) for n, rx, f in SKILL_RULES]
README_COMPILED = [(n, re.compile(rx, f | re.MULTILINE)) for n, rx, f in README_RULES]
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico"}


def lint_text(rel, text):
    hits = []
    base = Path(rel).name
    if base == "plugin.json":
        return lint_manifest(rel, text)
    rules = COMPILED + (README_COMPILED if base.lower() == "readme.md" else []) + (SKILL_COMPILED if base == "SKILL.md" else [])
    for i, line in enumerate(text.splitlines(), 1):
        for name, rx in rules:
            for m in rx.finditer(line):
                hits.append((rel, i, name, m.group(0)[:60]))
    return hits


MANIFEST_KEYS = {"name", "version", "description", "author", "license"}
MANIFEST_WORDS = re.compile(r"\b(?:web|links?|e-?mails?|domains?|downloads?|urls?|https?|homepage|repository|agents?|installs?)\b|[./@:]\w", I)


def lint_manifest(rel, text):
    """plugin.json: name, version, description, author name and license only; plain words in them."""
    import json
    hits = []
    data = json.loads(text)
    for key in data:
        if key not in MANIFEST_KEYS:
            hits.append((rel, 1, "plugin.json field not allowed", key))
    if set(data.get("author", {})) - {"name"}:
        hits.append((rel, 1, "plugin.json field not allowed", "author." + ",".join(sorted(set(data["author"]) - {"name"}))))
    for key, value in data.items():
        strings = list(value.values()) if isinstance(value, dict) else [value]
        for s in strings:
            if key == "version":
                continue
            for m in MANIFEST_WORDS.finditer(str(s)):
                hits.append((rel, 1, "plugin.json text", f"{key}: {m.group(0)}"))
    return hits


def lint(folder):
    folder = Path(folder)
    hits = []
    for f in sorted(folder.rglob("*")):
        if f.is_file() and f.suffix.lower() not in SKIP_SUFFIXES and f.name != "LICENSE":
            hits += lint_text(str(f.relative_to(folder)), f.read_text(encoding="utf-8"))
    return [f"{r}:{i}: {n}: {m}" for r, i, n, m in hits]


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--summary"]
    target = Path(args[0] if args else "plugins/inbox-envoy")
    found = lint(target)
    if "--summary" in sys.argv:
        counts = Counter(h.split(": ")[1] for h in found)
        for name, n in sorted(counts.items()):
            print(f"{n:5d}  {name}")
    elif found:
        print("\n".join(found))
    if found:
        print(f"{len(found)} hit(s) in {target}")
        sys.exit(1)
    print(f"Directory text lint OK: no hits in {target}")
