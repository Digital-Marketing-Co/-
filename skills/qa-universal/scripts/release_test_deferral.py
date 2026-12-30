"""Validate a live, revision-bound release evidence snapshot; never run or waive tests."""
from __future__ import annotations

import re
import time

VERSION = "1.0.0"
MAX_READBACK_AGE = 300
MAX_PASS_AGE = 86400
MAX_GATES = 1024
CONTEXT_KEYS = (
    "repository", "target_ref", "head_sha", "base_sha", "candidate_sha",
    "execution_context", "deployment_context", "policy_sha256",
    "dependency_sha256", "configuration_sha256",
)


def _text(value):
    return isinstance(value, str) and 0 < len(value.strip()) <= 1024


def _sha(value, sizes):
    return isinstance(value, str) and len(value) in sizes and re.fullmatch(r"[a-f0-9]+", value) is not None


def _time(value):
    return type(value) is int and 0 <= value < 2**63


def _context(value):
    return (isinstance(value, dict) and set(value) == set(CONTEXT_KEYS)
            and all(_text(value[k]) for k in CONTEXT_KEYS)
            and all(_sha(value[k], (40, 64)) for k in ("head_sha", "base_sha", "candidate_sha"))
            and all(_sha(value[k], (64,)) for k in ("policy_sha256", "dependency_sha256",
                                                     "configuration_sha256")))


def evaluate(current, proof, gate_ids, *, now=None):
    """Return a conservative plan; input truth must come from authorized provider readback.

    A DEFER_REDUNDANT_RETESTS result means every currently applicable gate has
    current executed PASS evidence. It defers only duplicate invocations, not the
    first execution of any gate, final reviews, or environment-specific checks.
    Times use UTC Unix seconds; the host can enforce an earlier expiration.
    """
    if now is None:
        now = int(time.time())

    def run(reason):
        return {"version": VERSION, "decision": "RUN_REQUIRED", "reason": reason,
                "defer_until": None, "reused": []}

    if not _time(now) or not _context(current):
        return run("INVALID_CURRENT_CONTEXT")
    if (not isinstance(gate_ids, (tuple, list)) or not 0 < len(gate_ids) <= MAX_GATES
            or not all(_text(g) for g in gate_ids) or len(set(gate_ids)) != len(gate_ids)):
        return run("INVALID_GATE_INVENTORY")
    if not isinstance(proof, dict) or proof.get("context") != current:
        return run("CONTEXT_CHANGED_OR_MISSING")
    if any(proof.get(k) is not True for k in
           ("production_ready", "readback_verified", "inventory_complete", "authorized", "karma_pass")):
        return run("READINESS_NOT_VERIFIED")
    if type(proof.get("unresolved_error_count")) is not int or proof["unresolved_error_count"] != 0:
        return run("UNRESOLVED_OR_UNKNOWN_ERRORS")
    if not _text(proof.get("provider_evidence")):
        return run("MISSING_PROVIDER_EVIDENCE")
    observed = proof.get("observed_at")
    if not _time(observed) or observed > now or now - observed > MAX_READBACK_AGE:
        return run("STALE_PROVIDER_READBACK")
    rows = proof.get("gates")
    if not isinstance(rows, (list, tuple)) or len(rows) != len(gate_ids):
        return run("INCOMPLETE_GATE_EVIDENCE")
    by_id = {}
    for row in rows:
        if not isinstance(row, dict) or not _text(row.get("gate_id")):
            return run("INVALID_GATE_EVIDENCE")
        gid = row["gate_id"]
        if gid not in gate_ids or gid in by_id:
            return run("MISMATCHED_GATE_INVENTORY")
        by_id[gid] = row
        if row.get("context") != current:
            return run("GATE_CONTEXT_CHANGED")
        if (row.get("status") != "completed" or row.get("conclusion") != "success"
                or row.get("executed") is not True or row.get("readback_verified") is not True
                or row.get("rerun_required") is not False):
            return run("GATE_NOT_ELIGIBLE")
        if not _text(row.get("run_id")) or not _text(row.get("evidence")):
            return run("MISSING_RUN_EVIDENCE")
        passed, expires = row.get("passed_at"), row.get("valid_until")
        if (not _time(passed) or not _time(expires) or passed > observed
                or now >= expires or now - passed >= MAX_PASS_AGE):
            return run("EXPIRED_OR_INVALID_PASS")
    deadline = min(min(r["valid_until"], r["passed_at"] + MAX_PASS_AGE) for r in rows)
    return {"version": VERSION, "decision": "DEFER_REDUNDANT_RETESTS", "reason": "CURRENT_CLEAN_BUILD",
            "defer_until": deadline,
            "reused": [{"gate_id": g, "run_id": by_id[g]["run_id"],
                        "evidence": by_id[g]["evidence"], "passed_at": by_id[g]["passed_at"]}
                       for g in gate_ids]}


def reviews_current(context, reviews, plan, *, now=None):
    """Additional full-context freshness check; use the existing terminal verifier too."""
    if now is None:
        now = int(time.time())
    if (not _context(context) or not _time(now) or not isinstance(reviews, list)
            or len(reviews) < 2 or not isinstance(plan, dict)
            or plan.get("decision") != "DEFER_REDUNDANT_RETESTS"
            or not isinstance(plan.get("reused"), list) or not plan["reused"]
            or not all(isinstance(row, dict) and _time(row.get("passed_at"))
                       for row in plan["reused"])
            or not _time(plan.get("defer_until")) or now >= plan["defer_until"]):
        return False
    latest_pass = max(row["passed_at"] for row in plan["reused"])
    return all(isinstance(review, dict) and review.get("release_context") == context
               and _time(review.get("reviewed_at"))
               and latest_pass <= review["reviewed_at"] <= now
               and now - review["reviewed_at"] < MAX_PASS_AGE
               for review in reviews[-2:])
