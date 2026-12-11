#!/usr/bin/env python3
"""Word-match lint for the Claude directory edition of Inbox Envoy (plugins/inbox-envoy).

The Anthropic plugin directory refuses plugins whose text contains commands or web addresses:
install or download steps, shell commands, package manager names, variables, names of settings
or credentials files, agent instruction files, hook names, command-line options, character codes,
address-like code, steps that start another AI agent, and links that are not plain [text](target).
Its check matches words, so this lint does too, and it is stricter than the check on purpose.

    python scripts/directory_text_lint.py [folder]     default: plugins/inbox-envoy

Prints file:line: category: match for each hit and exits 1, or prints OK and exits 0.
Skipped: images and LICENSE files. Allowed: web addresses in the homepage, repository and url
fields of plugin.json.
"""
import re
import sys
from pathlib import Path

TLDS = (r"(?:com|net|org|io|ai|dev|app|co|sh|so|xyz|me|info|biz|us|uk|de|fr|il|gg|cloud|tech"
        r"|site|page|invalid|example|local|email|mail)")
RULES = [
    ("web address", r"\b(?:https?|ftp|wss?|file)://\S*|\bmailto:\S+|\bwww\.\S+|/?\.well-known\b", True),
    ("email address", r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b", True),
    ("bare domain", r"\b[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)*\." + TLDS + r"\b(?![-\w])", True),
    ("install or download", r"\b\w*(?:install|download)\w*\b", True),
    ("package manager", r"\b(?:npm|npx|pnpm|yarn|pip|pip3|pipx|uv|uvx|bun|bunx|deno|brew|homebrew|cargo"
                        r"|gem|apt|apt-get|yum|dnf|conda|poetry|composer|nuget|choco|winget|snap)\b", True),
    ("shell command", r"\b(?:curl|wget|bash|zsh|sudo|chmod|chown|git (?:clone|pull|checkout|push)|docker"
                      r"|kubectl|powershell|cmd\.exe|python3?|node|nodejs|ssh|scp|rm -rf|eval|exec)\b"
                      r"|\bsource\s+[~./]\S*|^\s*\$ |`\s*\$ ", True),
    ("variable", r"\$\{?[A-Za-z_][A-Za-z0-9_.]*\}?", False),
    ("settings or credentials file", r"\.mcp\.json|\bmcp\.json|settings(?:\.local)?\.json|\.env\b|\.npmrc"
                                     r"|\.netrc|\.pypirc|\bcredentials?\b|\bsettings?\b|\bid_rsa\b|\.pem\b"
                                     r"|\.key\b|\btoken\.json|\bclient_secret\w*|\.claude/|\bkeychain\b", True),
    ("agent file", r"\b(?:CLAUDE|AGENTS|GEMINI|COPILOT)\.md\b|\.cursorrules\b|\bagents?/[\w.-]*|\bagent files?\b", True),
    ("hook name", r"\b(?:SessionStart|SessionEnd|PreToolUse|PostToolUse|UserPromptSubmit|Notification"
                  r"|SubagentStop|PreCompact|PostCompact|Stop)\b", False),
    ("hook name", r"\bhooks?\b", True),
    ("CLI option", r"(?<![\w-])--[a-zA-Z][\w-]*", False),
    ("character code", r"&#x?[0-9a-fA-F]+;|&[a-zA-Z]{2,8};", False),
    ("address-like code", r"\b(?:window|document|location|globalThis|self|parent|top|navigator|process)\.[A-Za-z_]\w*", False),
    ("starts another AI agent", r"\b(?:sub-?agents?|spawn\w*|claude\s+-p|codex exec"
                                r"|(?:start|launch|run)(?:s|es|ing)? (?:a|another|new|second) (?:ai )?agent)\b", True),
    ("odd link", r"\]\([^)]*\s[^)]*\)|\]\(<[^>]*>\)|<[a-z]+://[^>]*>", False),
]
COMPILED = [(name, re.compile(rx, re.IGNORECASE if nocase else 0)) for name, rx, nocase in RULES]
LINK_FIELD = re.compile(r'^\s*"(?:homepage|repository|url)"\s*:\s*"https://[^"\s]+"\s*,?\s*$')
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico"}


def lint_text(rel, text):
    hits = []
    for i, line in enumerate(text.splitlines(), 1):
        if Path(rel).name == "plugin.json" and LINK_FIELD.match(line):
            continue  # link fields in plugin.json are allowed by the directory's rules
        for name, rx in COMPILED:
            for m in rx.finditer(line):
                hits.append(f"{rel}:{i}: {name}: {m.group(0)[:60]}")
    return hits


def lint(folder):
    folder = Path(folder)
    hits = []
    for f in sorted(folder.rglob("*")):
        if f.is_file() and f.suffix.lower() not in SKIP_SUFFIXES and f.name != "LICENSE":
            hits += lint_text(str(f.relative_to(folder)), f.read_text(encoding="utf-8"))
    return hits


if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "plugins/inbox-envoy")
    found = lint(target)
    if found:
        print("\n".join(found))
        print(f"{len(found)} hit(s) in {target}")
        sys.exit(1)
    print(f"Directory text lint OK: no hits in {target}")
