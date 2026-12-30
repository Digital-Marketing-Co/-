"""A / ActiveTask: DON graph controller, delegating completion to the existing W."""
from __future__ import annotations

from contextvars import ContextVar
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
# Use the same canonical portable modules as their existing tests/hosts.
sys.path.insert(0, str(ROOT / "skills/don/scripts"))
sys.path.insert(0, str(ROOT / "skills/work/scripts"))
from don_model import Task, catalog_model, ordered_tasks
from completion_gates import run_w

VERSION = "1.0.0"
_ACTIVE = ContextVar("active_task_controller", default=False)


def run_a(host, *, root=ROOT, max_rounds=3, max_tasks=256, max_gate_rounds=5,
          discovery_only=False):
    """No new test engine: schedule scoped W adapters and retain W certifications."""
    if type(max_rounds) is not int or not 1 <= max_rounds <= 10:
        raise ValueError("task rounds must be 1..10")
    if type(max_tasks) is not int or not 1 <= max_tasks <= 1024:
        raise ValueError("task limit must be 1..1024")
    if type(max_gate_rounds) is not int or not 1 <= max_gate_rounds <= 20:
        raise ValueError("gate rounds must be 1..20")
    if type(discovery_only) is not bool:
        raise ValueError("discovery_only must be boolean")
    if _ACTIVE.get():
        raise ValueError("recursive A invocation")
    token = _ACTIVE.set(True)
    status, reason, rounds, unresolved, entries, model = "BLOCKED", None, 0, [], [], None

    def result():
        return {"version": VERSION, "status": status, "reason": reason, "rounds": rounds,
                "catalog_sha256": model.get("catalog_sha256") if model else None,
                "unresolved": unresolved, "tasks": entries}

    def discover():
        if host.cancelled() is not False:
            raise RuntimeError("cancelled")
        tasks = host.discover_tasks()
        return ordered_tasks(tasks, model, max_tasks=max_tasks)

    try:
        model = catalog_model(root)
        if model["case_collision_status"] == "BLOCKED":
            reason = "unresolved canonical identity collision"
            return result()
        for rounds in range(1, max_rounds + 1):
            snapshot = discover()
            unresolved = [t.id for t in snapshot]
            if discovery_only:
                status = "DISCOVERED"
                entries = [{"id": t.id, "condition": t.condition, "revision": t.revision,
                            "status": "NOT_TESTED"} for t in snapshot]
                return result()
            certified = set()
            certificates = {}
            changed = False
            for task in snapshot:
                if not set(task.requires).issubset(certified):
                    continue
                if host.cancelled() is not False:
                    reason = "cancelled"
                    return result()
                if host.authorize_task(task) is not True:
                    entries.append({"round": rounds, "id": task.id, "status": "BLOCKED", "reason": "scope not authorized"})
                    continue
                scoped = host.task_adapter(task)
                # Scope is a host-bound identity, not consent asserted by a label.
                if scoped.task_scope() != (task.id, task.scope) or scoped.discover().revision != task.revision:
                    entries.append({"round": rounds, "id": task.id, "status": "BLOCKED", "reason": "scope or revision mismatch"})
                    continue
                if discover() != snapshot:
                    changed = True
                    break
                if host.authorize_task(task) is not True or host.cancelled() is not False:
                    entries.append({"round": rounds, "id": task.id, "status": "BLOCKED", "reason": "scope no longer authorized"})
                    continue
                report = run_w(scoped, max_rounds=max_gate_rounds)
                observed = discover()
                # No completion on old graph, added dependencies or revised targets.
                if observed != snapshot:
                    changed = True
                    break
                if (report["status"] == "VERIFIED" and report["revision"] == task.revision
                        and scoped.task_scope() == (task.id, task.scope)
                        and host.authorize_task(task) is True):
                    certified.add(task.id)
                    certificates[task.id] = report
                    entries.append({"round": rounds, "id": task.id, "status": "VERIFIED", "revision": task.revision,
                                    "test_deferral": report.get("test_deferral", {}).get("decision", "NOT_DEFERRED")})
                else:
                    entries.append({"round": rounds, "id": task.id, "status": "BLOCKED", "reason": "W did not verify current scope"})
                unresolved = [t.id for t in snapshot if t.id not in certified]
            if changed or discover() != snapshot:
                # Rebuild the entire graph, not just the affected child; W owns
                # targeted gate reuse/repair on the next exact snapshot.
                continue
            if len(certified) == len(snapshot):
                # Recheck authority for all certified tasks before returning.
                # The host must independently confirm every W certificate at
                # the final readback. A never treats an old W result as a pass.
                # This confirmation is read-only, not a new round of test execution.
                current_ids = set()
                for task in snapshot:
                    if host.cancelled() is not False:
                        break
                    if host.authorize_task(task) is not True:
                        continue
                    report = certificates[task.id]
                    reuse = report.get("test_deferral")
                    if reuse and int(time.time()) >= reuse["recheck_at"]:
                        continue
                    from copy import deepcopy
                    if host.confirm_task(task, deepcopy(report)) is True:
                        if not reuse or int(time.time()) < reuse["recheck_at"]:
                            current_ids.add(task.id)
                unresolved = [t.id for t in snapshot if t.id not in current_ids]
                if discover() != snapshot:
                    continue
                if not unresolved:
                    if all(host.authorize_task(t) is True for t in snapshot) and discover() == snapshot and all(
                        not r.get("test_deferral") or int(time.time()) < r["test_deferral"]["recheck_at"]
                        for r in certificates.values()
                    ):
                        status, reason, unresolved = "VERIFIED", None, []
                        return result()
                    unresolved = [t.id for t in snapshot]
            reason = "outstanding or unauthorized tasks"
            return result()
        reason = "task round limit reached after graph drift"
        unresolved = [t.id for t in discover()]
        return result()
    except Exception:
        # Host callbacks can contain secrets in exception messages.
        reason = "invalid task snapshot, cancellation or host adapter failure"
        return result()
    finally:
        _ACTIVE.reset(token)
