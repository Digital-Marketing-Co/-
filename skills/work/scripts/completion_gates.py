"""Bounded W gate orchestration using authorized host handlers."""
from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from typing import Protocol

GATES = "completion gates"
_ACTIVE = ContextVar("w_active", default=False)
_SHARED = Path(__file__).resolve().parents[2] / "qa-universal/scripts/adaptive_initializer.py"
_spec = spec_from_file_location("w_shared_initializer", _SHARED)
_shared = module_from_spec(_spec)
_spec.loader.exec_module(_shared)
_deferral_spec = spec_from_file_location("shared_release_deferral", _SHARED.with_name("release_test_deferral.py"))
_deferral = module_from_spec(_deferral_spec)
_deferral_spec.loader.exec_module(_deferral)


@dataclass(frozen=True)
class Gate:
    id: str
    requires: tuple[str, ...] = ()


@dataclass(frozen=True)
class Snapshot:
    revision: str
    gates: tuple[Gate, ...]


@dataclass(frozen=True)
class Evidence:
    status: str
    revision: str
    evidence: str


class Adapter(Protocol):
    def discover(self) -> Snapshot: ...
    def authorize(self, gate: Gate) -> bool: ...
    def complete100(self, gate: Gate, revision: str) -> Evidence: ...
    def fixall(self, gate: Gate, assessment: Evidence) -> Evidence: ...
    def reviews(self, revision: str) -> list: ...
    def cancelled(self) -> bool: ...


class ReadinessAdapter(Adapter, Protocol):
    """Optional provider-backed read-only extension; existing adapters still work."""
    def production_context(self, snapshot: Snapshot) -> dict: ...
    def production_readiness(self, context: dict) -> dict: ...


class GateError(Exception):
    pass


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def _ordered(snapshot, max_gates):
    if not isinstance(snapshot, Snapshot) or not _nonempty(snapshot.revision):
        raise GateError("invalid candidate revision")
    if not isinstance(snapshot.gates, tuple) or not 0 < len(snapshot.gates) <= max_gates:
        raise GateError("empty or oversized gate inventory")
    by_id = {}
    for gate in snapshot.gates:
        if (not isinstance(gate, Gate) or not _nonempty(gate.id)
                or not isinstance(gate.requires, tuple)
                or any(not _nonempty(dep) for dep in gate.requires)):
            raise GateError("invalid gate definition")
        if gate.id in by_id or len(set(gate.requires)) != len(gate.requires):
            raise GateError("duplicate gate or prerequisite")
        by_id[gate.id] = gate
    if any(dep not in by_id for gate in by_id.values() for dep in gate.requires):
        raise GateError("missing prerequisite")
    # Iterative topological ordering: no call-stack growth for long chains.
    done, order = set(), []
    while len(order) < len(by_id):
        ready = [gate for gate in by_id.values()
                 if gate.id not in done and all(dep in done for dep in gate.requires)]
        if not ready:
            raise GateError("cyclic prerequisites")
        for gate in ready:
            order.append(gate)
            done.add(gate.id)
    return tuple(order)


def _evidence(value, revision):
    if (not isinstance(value, Evidence) or value.status not in ("PASS", "FAIL", "BLOCKED")
            or value.revision != revision or not _nonempty(value.evidence)):
        raise GateError("invalid or stale gate evidence")
    return value


def run_w(adapter: Adapter, *, max_rounds=5, max_gates=256, discovery_only=False):
    """Assess each gate and repair if needed; reuse verified clean release evidence only."""
    if type(max_rounds) is not int or not 1 <= max_rounds <= 20:
        raise ValueError("max_rounds must be 1..20")
    if type(max_gates) is not int or not 1 <= max_gates <= 1024:
        raise ValueError("max_gates must be 1..1024")
    if type(discovery_only) is not bool:
        raise ValueError("discovery_only must be boolean")
    if _ACTIVE.get():
        raise GateError("recursive W invocation")
    token = _ACTIVE.set(True)
    events, unresolved = [], []
    rounds, revision = 0, None
    last_reason = "final verification not established"

    def result(status, reason=None, terminal=None):
        return {"status": status, "reason": reason, "rounds": rounds,
                "revision": revision, "unresolved": list(unresolved),
                "events": events, "terminal": terminal}

    def check_cancel():
        if adapter.cancelled() is not False:
            raise GateError("cancelled")

    def discover():
        check_cancel()
        snap = adapter.discover()
        return snap, _ordered(snap, max_gates)

    def allowed(gate):
        check_cancel()
        if adapter.authorize(gate) is not True:
            raise GateError("gate outside authorized scope")

    def record(gate, phase, value):
        events.append({"gate": gate.id, "phase": phase, "status": value.status,
                       "revision": value.revision, "evidence": value.evidence})

    def ready_plan(snap, ordered):
        # Only an opt-in, authorized provider adapter may supply current evidence.
        get_context = getattr(adapter, "production_context", None)
        get_readiness = getattr(adapter, "production_readiness", None)
        if not callable(get_context) or not callable(get_readiness):
            return None, None
        check_cancel()
        try:
            context = get_context(snap)
            if not isinstance(context, dict) or context.get("candidate_sha") != snap.revision:
                return None, None
            # A host callback must not mutate the context on which evidence depends.
            from copy import deepcopy
            bound = deepcopy(context)
            proof = get_readiness(deepcopy(bound))
            if get_context(snap) != bound:
                return None, None
            plan = _deferral.evaluate(bound, proof, [g.id for g in ordered])
            return bound, plan
        except Exception:
            # Unknown evidence does not establish readiness. Run the ordinary path.
            return None, None

    try:
        snap, ordered = discover()
        revision = snap.revision
        unresolved = [gate.id for gate in ordered]
        if discovery_only:
            return result("DISCOVERED")
        for rounds in range(1, max_rounds + 1):
            revision = snap.revision
            unresolved = [gate.id for gate in ordered]
            # Confirm authority for the entire current inventory before any repair.
            for gate in ordered:
                allowed(gate)
            # Reuse actually executed checks only for the exact verified clean
            # release snapshot. Fresh independent final reviews remain mandatory.
            context, plan = ready_plan(snap, ordered)
            check_cancel()
            observed, observed_order = discover()
            if observed != snap:
                snap, ordered = observed, observed_order
                revision = snap.revision
                continue
            if plan and plan["decision"] == "DEFER_REDUNDANT_RETESTS":
                reviews = adapter.reviews(revision)
                terminal = _shared.completion(revision, reviews)
                observed, observed_order = discover()
                if observed != snap:
                    snap, ordered = observed, observed_order
                    revision = snap.revision
                    continue
                for gate in ordered:
                    allowed(gate)
                final_context, final_plan = ready_plan(snap, ordered)
                observed, observed_order = discover()
                if observed != snap:
                    snap, ordered = observed, observed_order
                    revision = snap.revision
                    continue
                for gate in ordered:
                    allowed(gate)
                observed, observed_order = discover()
                if observed != snap:
                    snap, ordered = observed, observed_order
                    revision = snap.revision
                    continue
                # A same-SHA environment/configuration change is invisible to
                # Snapshot.revision. Check it after the authorization callbacks.
                try:
                    terminal_context = adapter.production_context(snap)
                except Exception:
                    terminal_context = None
                observed, observed_order = discover()
                if observed != snap:
                    snap, ordered = observed, observed_order
                    revision = snap.revision
                    continue
                if (terminal["status"] == "VERIFIED" and final_context == context
                        and terminal_context == context
                        and final_plan and final_plan["decision"] == "DEFER_REDUNDANT_RETESTS"
                        and final_plan["reused"] == plan["reused"]
                        and _deferral.reviews_current(context, reviews, final_plan,
                                                      initial_plan=plan)):
                    for row in final_plan["reused"]:
                        events.append({"gate": row["gate_id"], "phase": "COMPLETE100",
                                       "status": "PASS", "revision": revision,
                                       "evidence": row["evidence"], "run_id": row["run_id"],
                                       "execution": "REUSED_EXECUTED_PASS"})
                        events.append({"gate": row["gate_id"], "phase": "FixAll",
                                       "status": "PASS", "revision": revision,
                                       "evidence": row["evidence"],
                                       "execution": "VERIFIED_NOOP"})
                        events.append({"gate": row["gate_id"], "phase": "REVALIDATE",
                                       "status": "PASS", "revision": revision,
                                       "evidence": row["evidence"],
                                       "execution": "REUSED_EXECUTED_PASS"})
                    unresolved = []
                    report = result("VERIFIED", terminal=terminal)
                    # A provider may shorten evidence validity. Never extend an
                    # earlier test-evidence expiry during the same decision.
                    final_plan["defer_until"] = min(plan["defer_until"], final_plan["defer_until"])
                    final_plan["recheck_at"] = min(final_plan["recheck_at"], final_plan["defer_until"])
                    report["test_deferral"] = final_plan
                    return report
                # A missing/changed review, context or proof never clears a gate.
                # Continue through the original assess/repair/revalidate path.
            changed = False
            repair_failures = set()
            inventory = {gate.id: gate for gate in ordered}
            for gate in ordered:
                if any(dep in repair_failures for dep in gate.requires):
                    repair_failures.add(gate.id)
                    continue
                allowed(gate)
                assessment = _evidence(adapter.complete100(gate, revision), revision)
                record(gate, "COMPLETE100", assessment)
                # Assessment must not mutate the candidate.
                observed, observed_order = discover()
                if observed != snap:
                    snap, ordered = observed, observed_order
                    changed = True
                    break
                allowed(gate)
                repair = adapter.fixall(gate, assessment)
                observed, observed_order = discover()
                revision = observed.revision
                repair = _evidence(repair, revision)
                record(gate, "FixAll", repair)
                if repair.status == "BLOCKED":
                    return result("BLOCKED", "FixAll reported a blocker")
                if repair.status != "PASS":
                    repair_failures.add(gate.id)
                snap = observed
                if {item.id: item for item in observed_order} != inventory:
                    ordered = observed_order
                    changed = True
                    break
            if changed:
                unresolved = [gate.id for gate in ordered]
                revision = snap.revision
                continue

            failed = set(repair_failures)
            for gate in ordered:
                allowed(gate)
                final = _evidence(adapter.complete100(gate, revision), revision)
                record(gate, "REVALIDATE", final)
                if final.status != "PASS":
                    failed.add(gate.id)
            unresolved = [gate.id for gate in ordered if gate.id in failed]
            observed, observed_order = discover()
            if observed != snap:
                snap, ordered = observed, observed_order
                revision = snap.revision
                unresolved = [gate.id for gate in ordered]
                continue
            if unresolved:
                last_reason = "unresolved gate assessments or repairs"
            if not unresolved:
                check_cancel()
                terminal = _shared.completion(revision, adapter.reviews(revision))
                observed, observed_order = discover()
                if observed == snap and terminal["status"] == "VERIFIED":
                    return result("VERIFIED", terminal=terminal)
                last_reason = terminal.get("reason", "candidate changed during final review")
                snap, ordered = observed, observed_order
                revision = snap.revision
                unresolved = [gate.id for gate in ordered]
        return result("BLOCKED", "round limit reached; " + last_reason)
    except GateError as exc:
        return result("BLOCKED", str(exc))
    except Exception:
        # Do not expose possibly sensitive host exception text.
        return result("BLOCKED", "host adapter failed")
    finally:
        _ACTIVE.reset(token)
