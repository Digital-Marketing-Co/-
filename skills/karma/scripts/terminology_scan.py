"""Deterministic, report-only terminology scan for explicitly scoped display text."""
import argparse
import hashlib
import json
import re
import sys

RULE = "KARMA-TERM-001"
TOKEN = re.compile(r"(?<!\w)(?ai:skills?)(?!\w)")
RECORD_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,79}\Z")
MAX_BYTES = 2 * 1024 * 1024
MAX_RECORDS = 10000


def replacement(token):
    word = "function" if len(token) == 5 else "functions"
    if token.isupper():
        return word.upper()
    if token.islower():
        return word
    return word.capitalize()


def scan(records):
    """Scan a display-string export; never includes raw text or snippets."""
    if not isinstance(records, list) or len(records) > MAX_RECORDS:
        raise ValueError("invalid record list")
    seen = set()
    findings = []
    protected = 0
    total_bytes = 0
    for record in records:
        if not isinstance(record, dict) or set(record) != {"id", "kind", "text"}:
            raise ValueError("invalid record fields")
        ident, kind, content = (record[key] for key in ("id", "kind", "text"))
        if (not isinstance(ident, str) or not RECORD_ID.fullmatch(ident)
                or ident in seen or kind not in ("display", "protected")
                or not isinstance(content, str)):
            raise ValueError("invalid record")
        seen.add(ident)
        encoded = content.encode("utf-8")
        total_bytes += len(encoded)
        if total_bytes > MAX_BYTES:
            raise ValueError("input too large")
        if kind == "protected":
            protected += 1
            continue
        byte_hash = hashlib.sha256(encoded).hexdigest()
        for m in TOKEN.finditer(content):
            start, end = m.span()
            evidence = json.dumps([RULE, ident, byte_hash, start, end], separators=(",", ":"))
            findings.append({
                "record": ident,
                "range": [start, end],
                "suggested": replacement(m.group()),
                "fingerprint": hashlib.sha256(evidence.encode("ascii")).hexdigest(),
            })
    return {
        "rule": RULE,
        "scanned": len(records) - protected,
        "protected_skipped": protected,
        "match_count": len(findings),
        "findings": findings,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    try:
        payload = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(payload) > MAX_BYTES:
            raise ValueError("input too large")
        report = scan(json.loads(payload.decode("utf-8")))
    except (ValueError, UnicodeError, RecursionError):
        print("Terminology scan rejected: check the bounded UTF-8 JSON export.", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True))
    return 1 if report["match_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
