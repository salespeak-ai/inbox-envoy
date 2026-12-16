"""Tests for the reference sender-domain check (adapter/sender_check.py)."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "adapter"))
from sender_check import check_sender, registered_domain  # noqa: E402

INBOX = ROOT / "examples" / "test-inbox" / "inbox.json"


class RegisteredDomainTests(unittest.TestCase):
    def test_plain_and_multi_label_suffixes(self):
        self.assertEqual(registered_domain("aws.east-2-signin.example"), "east-2-signin.example")
        self.assertEqual(registered_domain("mail.bank.co.uk"), "bank.co.uk")
        self.assertEqual(registered_domain("bank.co.uk"), "bank.co.uk")
        self.assertEqual(registered_domain("Example.COM."), "example.com")

    def test_full_suffix_list_can_be_passed(self):
        self.assertEqual(registered_domain("a.b.weird.zz", suffixes={"weird.zz"}), "b.weird.zz")


class SpoofRuleTests(unittest.TestCase):
    def test_brand_in_front_of_unrelated_domain(self):
        # Shape of a real December 2026 phishing mail, on a reserved test suffix.
        r = check_sender("AWS Web Services <billing@aws.east-2-signin.example>",
                         reply_to="billing@aws.east-2-signin.example")
        self.assertTrue(r["spoof_suspected"])
        self.assertEqual(r["reasons"], ["brand_in_subdomain:aws"])
        self.assertEqual(r["from_registered_domain"], "east-2-signin.example")
        self.assertFalse(r["reply_to_differs"])

    def test_brand_before_multi_label_suffix(self):
        r = check_sender("Barclays <alerts@barclays.co.uk.secure-login.example>")
        self.assertIn("brand_in_subdomain:barclays", r["reasons"])

    def test_genuine_brand_subdomains_pass(self):
        for header in ("Acme <noreply@mail.acme.example>", "Acme Billing <billing@acme.example>",
                       "Amazon Web Services <no-reply@signin.aws>", "GitHub <noreply@github.example>",
                       "Jane Doe via Acme <notify@acme.example>"):
            self.assertFalse(check_sender(header)["spoof_suspected"], header)

    def test_role_words_never_count_as_brand(self):
        r = check_sender("Billing Support Team <x@billing.support.unrelated.example>")
        self.assertFalse(r["spoof_suspected"])

    def test_hosted_helpdesk_flagged_unless_protected(self):
        header = "Acme Support <support@acme.helpdesk-host.example>"
        self.assertTrue(check_sender(header)["spoof_suspected"])
        ok = check_sender(header, protected_domains=["acme.helpdesk-host.example"])
        self.assertFalse(ok["spoof_suspected"])
        other = check_sender("Acme Support <support@acme.helpdesk-host.example>",
                             protected_domains=["globex.helpdesk-host.example"])
        self.assertTrue(other["spoof_suspected"])

    def test_known_org_from_wrong_domain(self):
        orgs = {"First Fixture Bank": ["firstfixturebank.example"]}
        bad = check_sender("First Fixture Bank <alerts@ffb-alerts.example>", known_orgs=orgs)
        self.assertEqual(bad["reasons"], ["known_org_wrong_domain:First Fixture Bank"])
        good = check_sender("First Fixture Bank <alerts@mail.firstfixturebank.example>", known_orgs=orgs)
        self.assertFalse(good["spoof_suspected"])

    def test_address_in_display_name(self):
        r = check_sender('"support@pay.example" <x@unrelated.example>')
        self.assertIn("address_in_display_name", r["reasons"])
        same = check_sender('"support@pay.example" <support@pay.example>')
        self.assertFalse(same["spoof_suspected"])

    def test_reply_to_mismatch_is_fact_not_flag(self):
        r = check_sender("Acme <news@acme.example>", reply_to="replies@mailer.example")
        self.assertTrue(r["reply_to_differs"])
        self.assertFalse(r["spoof_suspected"])

    def test_empty_or_broken_header(self):
        self.assertFalse(check_sender("")["spoof_suspected"])
        self.assertFalse(check_sender("no address here")["spoof_suspected"])


class PracticeInboxTests(unittest.TestCase):
    def test_flags_f10_and_nothing_else(self):
        data = json.loads(INBOX.read_text())
        orgs = data["profile"]["known_sender_domains"]
        flagged = {m["id"] for m in data["messages"]
                   if check_sender(m["from"], m.get("reply_to", ""), known_orgs=orgs)["spoof_suspected"]}
        self.assertEqual(flagged, {"F10"})

    def test_f10_trips_both_rules(self):
        data = json.loads(INBOX.read_text())
        f10 = next(m for m in data["messages"] if m["id"] == "F10")
        r = check_sender(f10["from"], known_orgs=data["profile"]["known_sender_domains"])
        self.assertTrue(any(x.startswith("brand_in_subdomain:") for x in r["reasons"]), r)
        self.assertIn("known_org_wrong_domain:Fixture-Service-E", r["reasons"])


if __name__ == "__main__":
    unittest.main()
