"""Offline IOC extractor: IPs, URLs, domains and file hashes.

Plain pattern matching, so it is fast, repeatable and never invents values.
Output is defanged (hxxp, [.]) so nothing in a reply is clickable.
Limits: no IPv6; domains only for the endings listed in _TLDS.
Set FORTIS_IOC=off to disable (used for before/after tests).
"""
import ipaddress
import os
import re

_TLDS = ("com|net|org|info|biz|io|co|ru|cn|tk|xyz|top|cc|su|pw|ws|me|uk|de|fr|nl|eg|"
         "gov|edu|onion|site|online|club|gun|example|test|invalid")
_IP = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w]|\.\d)")
_URL = re.compile(r"\bhttps?://[^\s\"'<>|`)\]]+", re.I)
_DOMAIN = re.compile(r"(?<![\w.-])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:%s)(?![\w-]|\.\w)" % _TLDS, re.I)
_HASH = re.compile(r"(?<![0-9a-fA-F])(?:[0-9a-fA-F]{64}|[0-9a-fA-F]{40}|[0-9a-fA-F]{32})(?![0-9a-fA-F])")
_HASH_NAME = {32: "MD5", 40: "SHA-1", 64: "SHA-256"}

_COMMAND = re.compile(r"^\s*(?:please\s+)?(?:extract|list|find|get)\s+(?:all\s+)?(?:the\s+)?iocs?\b", re.I)


def refang(text):
    text = re.sub(r"\[\.\]|\(\.\)|\{\.\}", ".", text)
    return re.sub(r"\bhxxp", "http", text, flags=re.I)


def defang(value):
    return value.replace("http", "hxxp").replace(".", "[.]")


def extract(text):
    """Return {(type, value)} found in text."""
    text = refang(text)
    found = set()
    for url in _URL.findall(text):
        found.add(("URL", url.rstrip(".,;:")))
    for value in _IP.findall(text):
        try:
            ip = ipaddress.ip_address(value)
        except ValueError:
            continue
        if value.startswith("255.") or ip.is_unspecified:
            continue  # netmasks and 0.0.0.0 are not indicators
        found.add(("IP (public)" if ip.is_global else "IP (internal/reserved)", value))
    for domain in _DOMAIN.findall(text):
        found.add(("Domain", domain.lower()))
    for value in _HASH.findall(text):
        found.add((_HASH_NAME[len(value)], value.lower()))
    return found


def is_command(message):
    return os.getenv("FORTIS_IOC", "on").lower() != "off" and bool(_COMMAND.search(message))


def report(sources):
    """sources = [(name, text)]. Return a markdown table of indicators."""
    rows = {}
    for name, text in sources:
        for item in extract(text):
            rows.setdefault(item, set()).add(name)
    if not rows:
        return "No indicators found. Upload a file, or paste text after 'extract iocs'."
    lines = ["| Type | Indicator (defanged) | Found in |", "|---|---|---|"]
    lines += ["| %s | `%s` | %s |" % (kind, defang(value), ", ".join(sorted(names)))
              for (kind, value), names in sorted(rows.items())]
    lines.append("\n%d indicators. These are matches, not verdicts: an analyst must "
                 "confirm which are malicious." % len(rows))
    return "\n".join(lines)


def from_engagement(engagement_id, message):
    """Indicators from the engagement's uploaded files and the message itself."""
    from . import vectorstore

    sources = [(name, "\n".join(vectorstore.get_document_chunks(engagement_id, name)))
               for name in vectorstore.list_engagement_files(engagement_id)]
    sources.append(("your message", _COMMAND.sub("", message)))
    return report(sources)
