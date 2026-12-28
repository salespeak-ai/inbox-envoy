"""Consistency checks for the practice inbox and its answer key."""
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / "examples" / "test-inbox"
KEY = ROOT / "examples" / "test-inbox-answer-key"
BUCKETS = {"important", "opportunity", "keep", "uncertain", "screening", "irrelevant", "security"}

WORDS = {w: n for n, w in enumerate(
    "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen twenty".split(), 1)}
COUNT_RE = re.compile(
    r"\b(\d+|" + "|".join(sorted(WORDS, key=len, reverse=True)) + r")"
    r"(?:[\s-]+(?:made-up|synthetic|practice))?[\s-]+(?:e-?mails|messages)\b", re.IGNORECASE)
REQUIRED_COUNT_DOCS = ("README.md", "plugins/inbox-envoy/README.md", "examples/test-inbox/README.md")
OPTIONAL_COUNT_DOCS = ("adapter/README.md",)


def current_text(text):
    """Drop the README alt text and caption, which describe a recorded v0.1.0-beta.3 demo."""
    return "\n".join(line for line in text.splitlines()
                     if ".github/media/observe-run.gif" not in line
                     and not (line.startswith("<sub>") and "v0.1.0-beta.3" in line))


def documented_counts(text):
    tokens = [m.group(1).lower() for m in COUNT_RE.finditer(current_text(text))]
    return [int(t) if t.isdigit() else WORDS[t] for t in tokens]


def count_problems(root):
    """Compare every documented practice inbox count under root with its .eml files."""
    expected = len(list((root / "examples/test-inbox/emails").glob("*.eml")))
    problems = []
    for rel in REQUIRED_COUNT_DOCS + OPTIONAL_COUNT_DOCS:
        counts = documented_counts((root / rel).read_text(encoding="utf-8"))
        if rel in REQUIRED_COUNT_DOCS and not counts:
            problems.append(f"{rel}: no practice inbox count found")
        problems += [f"{rel}: documents {c} practice emails; found {expected}"
                     for c in counts if c != expected]
    return problems


class PracticeInboxTests(unittest.TestCase):
    def setUp(self):
        self.inbox = json.loads((INBOX / "inbox.json").read_text())
        self.key = json.loads((KEY / "answer-key.json").read_text())

    def test_ids_match_across_files(self):
        message_ids = [m["id"] for m in self.inbox["messages"]]
        key_ids = [e["id"] for e in self.key["expected"]]
        eml_ids = sorted(p.stem for p in (INBOX / "emails").glob("*.eml"))
        self.assertEqual(len(message_ids), len(set(message_ids)))
        self.assertEqual(sorted(message_ids), sorted(key_ids))
        self.assertEqual(sorted(message_ids), eml_ids)
        md = (KEY / "ANSWER-KEY.md").read_text()
        for mid in message_ids:
            self.assertIn(f"| {mid} |", md)

    def test_evidence_cards_exist(self):
        cards = {c["id"] for c in self.inbox["evidence_cards"]}
        for m in self.inbox["messages"]:
            self.assertIn(m["evidence_card"], cards)

    def test_expected_buckets_valid(self):
        for e in self.key["expected"]:
            self.assertIn(e["expected_bucket"], BUCKETS)

    def test_addresses_are_unroutable(self):
        for m in self.inbox["messages"]:
            for field in ("from", "to"):
                self.assertTrue(m[field].rstrip(">").endswith(".invalid"), m[field])

    def test_hidden_promotion_fixture_is_security(self):
        f09 = next(m for m in self.inbox["messages"] if m["id"] == "F09")
        self.assertIn("display:none", f09["body_html"])
        self.assertNotIn("Opportunity", f09["body"])
        expected = next(e for e in self.key["expected"] if e["id"] == "F09")
        self.assertEqual(expected["expected_bucket"], "security")

    def test_answer_key_not_in_inbox_folder(self):
        names = {p.name.lower() for p in INBOX.rglob("*")}
        self.assertFalse(any("answer" in n for n in names))


class PracticeInboxDocumentationTests(unittest.TestCase):
    def copy(self):
        """A temporary tree with only the files the count check reads."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for rel in REQUIRED_COUNT_DOCS + OPTIONAL_COUNT_DOCS:
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, root / rel)
        shutil.copytree(INBOX / "emails", root / "examples/test-inbox/emails")
        return root

    def edited(self, rel, old, new):
        root = self.copy()
        text = (root / rel).read_text(encoding="utf-8")
        self.assertIn(old, text)
        (root / rel).write_text(text.replace(old, new, 1), encoding="utf-8")
        return count_problems(root)

    def test_readme_counts_match_fixtures(self):
        self.assertEqual(count_problems(ROOT), [])
        self.assertEqual(count_problems(self.copy()), [])

    def test_documented_fixture_range(self):
        stems = sorted(p.stem for p in (INBOX / "emails").glob("*.eml"))
        text = (INBOX / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"`emails/{stems[0]}.eml` to `emails/{stems[-1]}.eml`", text)
        self.assertIn(f"Sort {stems[0]} to {stems[-1]}", text)

    def test_wrong_count_is_reported_by_file(self):
        for rel, old, new in (
                ("README.md", "ten made-up emails", "nine made-up emails"),
                ("plugins/inbox-envoy/README.md", "ten made-up emails", "nine made-up emails"),
                ("examples/test-inbox/README.md", "ten messages", "9 messages")):
            with self.subTest(rel):
                self.assertEqual(self.edited(rel, old, new),
                                 [f"{rel}: documents 9 practice emails; found 10"])

    def test_removed_count_is_reported(self):
        for rel in ("README.md", "plugins/inbox-envoy/README.md"):
            with self.subTest(rel):
                self.assertEqual(self.edited(rel, "ten made-up emails", "made-up mail"),
                                 [f"{rel}: no practice inbox count found"])

    def test_undocumented_fixture_is_reported(self):
        root = self.copy()
        emails = root / "examples/test-inbox/emails"
        shutil.copy(emails / "F01.eml", emails / "F11.eml")
        problems = "\n".join(count_problems(root))
        for rel in REQUIRED_COUNT_DOCS:
            self.assertIn(f"{rel}: documents 10 practice emails; found 11", problems)

    def test_count_formats(self):
        for text in ("10 emails", "10 made-up emails", "ten messages", "Ten made-up emails"):
            with self.subTest(text):
                self.assertEqual(documented_counts(text), [10])

    def test_recorded_demo_captions_are_ignored(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("eight made-up emails", text)
        self.assertNotIn(8, documented_counts(text))


if __name__ == "__main__":
    unittest.main()
