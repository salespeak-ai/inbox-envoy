"""Reference sender-domain check for Inbox Envoy triage (Python 3.9+ standard library only).

Runs in host code before the classifier reads a message, so a model cannot talk its way past it.
It compares the brand a sender claims in its display name with the domain the mail actually
comes from, and returns facts plus a `spoof_suspected` decision for the fixed overrides in
SKILL.md ("Triage isolation").

Rules (any one sets spoof_suspected):
  A. brand_in_subdomain: a distinctive display-name word appears as a subdomain label but not in
     the registered domain. Example: "AWS Web Services" <billing@aws.east-2-signin.com>; the
     registered domain is east-2-signin.com, and "aws" sits only in front of it.
  B. known_org_wrong_domain: the display name names an organization the user's profile links to
     known registered domains, and the mail comes from none of them.
  C. address_in_display_name: the display name holds a full address whose registered domain
     differs from the real sending domain.

A Reply-To on another registered domain is reported as a fact, never a flag by itself: mailing
services use it legitimately.

Not covered: typo domains with no brand in the display name (for example a bare "Billing" from a
misspelled domain). Those stay with the classifier and the provider's own filters.

`registered_domain` uses a small built-in suffix list. Hosts should pass the full Public Suffix
List as `suffixes`; without it, uncommon multi-label suffixes resolve one level too high.
"""
import re
from email.utils import parseaddr

# Multi-label public suffixes common enough to matter without the full list.
DEFAULT_SUFFIXES = frozenset({
    "co.uk", "org.uk", "ac.uk", "gov.uk", "me.uk", "ltd.uk", "plc.uk",
    "com.au", "net.au", "org.au", "edu.au", "gov.au",
    "co.nz", "org.nz", "co.jp", "ne.jp", "or.jp", "co.kr", "co.in", "net.in", "org.in",
    "com.br", "com.mx", "com.ar", "com.cn", "com.hk", "com.sg", "com.tw", "com.tr",
    "co.za", "co.il", "org.il", "com.my", "com.ph", "com.vn", "co.id",
})

# Words that say what a mailbox does, not who sends it. They never count as a brand.
GENERIC = frozenset({
    "the", "and", "for", "from", "via", "team", "mail", "email", "support", "help", "helpdesk",
    "billing", "bill", "bills", "invoice", "invoices", "payment", "payments", "account", "accounts",
    "service", "services", "web", "online", "info", "news", "newsletter", "notify", "notification",
    "notifications", "alert", "alerts", "security", "secure", "login", "signin", "sign", "verify",
    "verification", "noreply", "reply", "admin", "customer", "customers", "care", "sales", "office",
    "official", "update", "updates", "portal", "center", "centre", "dept", "department", "inc",
    "llc", "ltd", "corp", "company", "group", "global", "www", "com", "net", "org",
})

_WORD = re.compile(r"[a-z0-9]+")


def registered_domain(host, suffixes=DEFAULT_SUFFIXES):
    """Return the registrable part of `host` (the public suffix plus one label)."""
    labels = [x for x in host.lower().strip(".").split(".") if x]
    if len(labels) <= 2:
        return ".".join(labels)
    for size in range(len(labels) - 1, 0, -1):
        if ".".join(labels[-size:]) in suffixes:
            return ".".join(labels[-size - 1:])
    return ".".join(labels[-2:])


def _domain(address):
    _, addr = parseaddr(address or "")
    return addr.rpartition("@")[2].lower().strip(".") if "@" in addr else ""


def _words(text):
    return {w for w in _WORD.findall(text.lower()) if len(w) >= 3 and w not in GENERIC}


def _norm(text):
    return " ".join(_WORD.findall(text.lower()))


def check_sender(from_header, reply_to="", known_orgs=None, protected_domains=(), suffixes=DEFAULT_SUFFIXES):
    """Return sender facts and the spoof decision for one message.

    from_header: the raw From header, for example 'AWS Web Services <billing@aws.example>'.
    known_orgs: {organization name: [registered domains seen on its genuine past mail]}, from the
        user's private relevance profile.
    protected_domains: full sending domains of protected correspondents. A match exempts rule A
        only, so a known vendor's hosted helpdesk subdomain is not flagged. Matching is on the full
        domain, never the registered one, so another tenant of the same host is not exempt.
    """
    display, _ = parseaddr(from_header or "")
    host = _domain(from_header)
    reg = registered_domain(host, suffixes) if host else ""
    sub_labels = host[: -len(reg)].strip(".").split(".") if host and host != reg else []
    reasons = []

    if host and host not in {d.lower() for d in protected_domains}:
        sub_words = set().union(*(_words(lbl.replace("-", " ")) for lbl in sub_labels)) if sub_labels else set()
        reg_text = reg.replace(".", " ").replace("-", " ")
        hits = sorted(w for w in _words(display) & sub_words if w not in reg_text)
        if hits:
            reasons.append("brand_in_subdomain:" + ",".join(hits))

    shown = _norm(display)
    for org, domains in (known_orgs or {}).items():
        name = _norm(org)
        if name and re.search(r"\b" + re.escape(name) + r"\b", shown):
            allowed = {registered_domain(d, suffixes) for d in domains}
            if reg not in allowed:
                reasons.append("known_org_wrong_domain:" + org)

    for addr in re.findall(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)", display):
        if registered_domain(addr, suffixes) != reg:
            reasons.append("address_in_display_name")
            break

    reply_host = _domain(reply_to)
    reply_reg = registered_domain(reply_host, suffixes) if reply_host else ""
    return {
        "from_domain": host,
        "from_registered_domain": reg,
        "reply_to_registered_domain": reply_reg,
        "reply_to_differs": bool(reply_reg) and reply_reg != reg,
        "spoof_suspected": bool(reasons),
        "reasons": reasons,
    }
