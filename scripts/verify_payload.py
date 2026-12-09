#!/usr/bin/env python3
"""Verify an AgentBus payload against its payload_sha256.

Notion's view and rows query modes escape punctuation with a backslash
(for example \\{ and \\_). AgentBus payloads never contain a legitimate
backslash, so the rule is: replace every backslash followed by an ASCII
punctuation character with that character, then hash the UTF-8 bytes.

With --delink, a failed check is retried after replacing every Markdown
link whose text equals its target without the scheme, such as
[SKILL.md](http://SKILL.md), by its text alone (Notion auto-links dotted
names). Standard library only.

Exit status: 0 = match, 1 = mismatch, 2 = usage error.
"""
import argparse
import hashlib
import re
import string
import sys

_PUNCT = re.escape(string.punctuation)
_ESCAPE_RE = re.compile(r"\\([" + _PUNCT + r"])")
_LINK_RE = re.compile(r"\[([^\]]+)\]\(([a-zA-Z][a-zA-Z0-9+.-]*://)([^)]+)\)")


def unescape(text: str) -> str:
    """Undo Notion's Markdown escaping: backslash + ASCII punctuation -> punctuation."""
    return _ESCAPE_RE.sub(r"\1", text)


def delink(text: str) -> str:
    """Replace [x](scheme://x) by x when the link text equals the target without its scheme."""
    def repl(m):
        label, target = m.group(1), m.group(3)
        return label if label == target else m.group(0)
    return _LINK_RE.sub(repl, text)


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def verify(payload_as_read: str, expected_sha256: str, allow_delink: bool = False):
    """Return (ok, method, digest). method is 'unescape' or 'unescape+delink'."""
    expected = expected_sha256.strip().lower()
    text = unescape(payload_as_read)
    digest = sha256_hex(text)
    if digest == expected:
        return True, "unescape", digest
    if allow_delink:
        text2 = delink(text)
        digest2 = sha256_hex(text2)
        if digest2 == expected:
            return True, "unescape+delink", digest2
    return False, "unescape" + ("+delink" if allow_delink else ""), digest


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--payload", help="payload text as read from Notion (reads stdin if omitted)")
    p.add_argument("--sha256", help="expected payload_sha256; if omitted, print the hash only")
    p.add_argument("--delink", action="store_true", help="retry after removing auto-generated links")
    args = p.parse_args(argv)

    payload = args.payload if args.payload is not None else sys.stdin.read().rstrip("\n")
    if not args.sha256:
        print(sha256_hex(unescape(payload)))
        return 0
    if not re.fullmatch(r"[0-9a-fA-F]{64}", args.sha256.strip()):
        print("error: --sha256 must be 64 hex characters", file=sys.stderr)
        return 2
    ok, method, digest = verify(payload, args.sha256, args.delink)
    if ok:
        print(f"OK ({method}) {digest}")
        return 0
    print(f"MISMATCH ({method}) computed {digest}, expected {args.sha256.strip().lower()}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
