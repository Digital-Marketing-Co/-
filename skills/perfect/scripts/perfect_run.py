#!/usr/bin/env python3
"""Offline PERFECT command resolver and revision-bound release report; no inference or host hooks."""
import argparse
import json
import re

ALIASES = frozenset(("perfect", "4629", "6429", "prfct", "prf", "prfc", "per"))
STAGES = ("recovery", "requirements", "baseline", "improvements", "implementation",
          "sources", "logic", "math", "legal_review", "qa", "vqa", "regression", "verification")

def resolve(command):
    """Resolve only explicit leading slash/@ commands or exact bare names; preserve payload."""
    match = re.match(r"^\s*([/@]?)([A-Za-z0-9]+)(?=\s|$)", command)
    if not match:
        return None
    prefix, name = match.groups()
    name = name.lower()
    if name == "p" and prefix != "@":
        return ("proceed", command[match.end():])
    if name in ALIASES and (prefix or not command[match.end():].strip()):
        return ("perfect", command[match.end():])
    return None

def report(revision, records):
    """Records are reviewer attestations, not independently executed tests."""
    if not isinstance(revision, str) or not revision.strip():
        raise ValueError("revision required")
    result = {}
    for stage in STAGES:
        record = records.get(stage, {})
        status = record.get("status", "NOT TESTED")
        if status not in ("PASS", "FAIL", "BLOCKED", "NOT TESTED", "NOT APPLICABLE"):
            raise ValueError("invalid status")
        if status in ("PASS", "NOT APPLICABLE") and (
            record.get("revision") != revision or not record.get("evidence", "").strip()
        ):
            status = "BLOCKED"
        result[stage] = status
    complete = all(status in ("PASS", "NOT APPLICABLE") for status in result.values())
    for stage in ("qa", "vqa"):
        rec = records.get(stage, {})
        if result[stage] == "PASS":
            passes = rec.get("passes", [])
            if (not isinstance(passes, list) or len(passes) < 2 or
                not all(isinstance(p, str) and p.strip() for p in passes[-2:]) or
                passes[-2] == passes[-1]):
                result[stage] = "BLOCKED"
                complete = False
    return {"revision": revision, "stages": result,
            "status": "REVIEWER ATTESTED" if complete else "NOT VERIFIED",
            "independent_execution": False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--command")
    parser.add_argument("--revision")
    parser.add_argument("--records")
    args = parser.parse_args()
    if args.command is not None:
        print(json.dumps(resolve(args.command)))
    elif args.revision and args.records:
        with open(args.records, encoding="utf-8") as source:
            print(json.dumps(report(args.revision, json.load(source)), indent=2))
    else:
        parser.error("provide --command or --revision and --records")

if __name__ == "__main__":
    main()
