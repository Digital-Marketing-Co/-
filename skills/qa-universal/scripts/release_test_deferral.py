"""Validate a live, revision-bound release evidence snapshot; never run or waive tests."""
from __future__ import annotations

import hashlib
import json
import re
import time

VERSION = "1.1.0"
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


def _fingerprint(context, reused):
    """Bind review evidence to the exact context and executed run set."""
    raw = json.dumps({"context": context, "runs": sorted(reused, key=lambda r: r["gate_id"])},
                     sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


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
                "defer_until": None, "recheck_at": None, "reused": []}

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
    if not _time(observed) or observed > now or now - observed >= MAX_READBACK_AGE:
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
    reused = [{"gate_id": g, "run_id": by_id[g]["run_id"],
               "evidence": by_id[g]["evidence"], "passed_at": by_id[g]["passed_at"]}
              for g in gate_ids]
    return {"version": VERSION, "decision": "DEFER_REDUNDANT_RETESTS", "reason": "CURRENT_CLEAN_BUILD",
            "defer_until": deadline, "recheck_at": min(deadline, observed + MAX_READBACK_AGE),
            "observed_at": observed, "provider_evidence": proof["provider_evidence"],
            "release_evidence_sha256": _fingerprint(current, reused), "reused": reused}


def _valid_plan(context, plan, now):
    if (not isinstance(plan, dict) or plan.get("version") != VERSION
            or plan.get("decision") != "DEFER_REDUNDANT_RETESTS"
            or not _time(plan.get("observed_at")) or not _text(plan.get("provider_evidence"))
            or not _time(plan.get("defer_until")) or not _time(plan.get("recheck_at"))
            or not plan["observed_at"] <= now < plan["recheck_at"]
            or plan["recheck_at"] != min(plan["defer_until"], plan["observed_at"] + MAX_READBACK_AGE)):
        return False
    rows = plan.get("reused")
    if not isinstance(rows, list) or not 0 < len(rows) <= MAX_GATES:
        return False
    if not all(isinstance(r, dict) and set(r) == {"gate_id", "run_id", "evidence", "passed_at"}
               and all(_text(r[k]) for k in ("gate_id", "run_id", "evidence"))
               and _time(r["passed_at"]) and r["passed_at"] <= plan["observed_at"]
               and now - r["passed_at"] < MAX_PASS_AGE for r in rows):
        return False
    if len({r["gate_id"] for r in rows}) != len(rows):
        return False
    return plan.get("release_evidence_sha256") == _fingerprint(context, rows)


def reviews_current(context, reviews, plan, *, initial_plan=None, now=None):
    """Check current readback and bind independent reviews to the actual run set.

    If the provider was reread after review, the first snapshot anchors the review
    timestamp; the second must be current and show exactly the same executions.
    The shared COMPLETE100 verifier remains required.
    """
    if now is None:
        now = int(time.time())
    if not _context(context) or not _time(now) or not _valid_plan(context, plan, now):
        return False
    first = plan if initial_plan is None else initial_plan
    if (not isinstance(first, dict) or not _time(first.get("observed_at"))
            or first["observed_at"] > plan["observed_at"]
            or not _valid_plan(context, first, first["observed_at"])
            or now >= first["defer_until"]
            or first["release_evidence_sha256"] != plan["release_evidence_sha256"]
            or not isinstance(reviews, list) or len(reviews) < 2):
        return False
    latest_pass = max(row["passed_at"] for row in plan["reused"])
    return all(isinstance(review, dict) and review.get("release_context") == context
               and review.get("release_evidence_sha256") == plan["release_evidence_sha256"]
               and _time(review.get("reviewed_at"))
               and max(latest_pass, first["observed_at"]) <= review["reviewed_at"] <= now
               and now - review["reviewed_at"] <= MAX_READBACK_AGE
               for review in reviews[-2:])
