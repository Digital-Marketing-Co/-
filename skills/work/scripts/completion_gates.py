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
    """Execute every gate's COMPLETE100 and FixAll, then verify the final revision."""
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
