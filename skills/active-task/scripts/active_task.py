"""DON-derived ActiveTask coordinator: delegates gates to W, never provisions a host."""
from __future__ import annotations

from contextvars import ContextVar
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

_SKILLS = Path(__file__).resolve().parents[2]
def _load(name, path):
    # Modules use postponed dataclass annotations; register before execution.
    import sys
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

W = _load("active_task_w", _SKILLS / "work/scripts/completion_gates.py")
SHARED = W._shared
_ACTIVE = ContextVar("active_task_running", default=False)

@dataclass(frozen=True)
class Task:
    id: str
    revision: str
    requires: tuple[str, ...] = ()
    functions: tuple[str, ...] = ()
    gates: tuple[str, ...] = ()
    # Dynamic host inventory: repository implementations, runtime targets,
    # 404 incidents, latency observations and other task-local structures.
    data: dict = field(default_factory=dict)

@dataclass(frozen=True)
class Snapshot:
    revision: str
    tasks: tuple[Task, ...]
    data: dict = field(default_factory=dict)

class Blocked(Exception):
    pass

def _text(value):
    return isinstance(value, str) and bool(value.strip())

def ordered(snapshot, catalog, limit):
    if not isinstance(snapshot, Snapshot) or not _text(snapshot.revision):
        raise Blocked("invalid DON snapshot")
    if not isinstance(snapshot.tasks, tuple) or not 0 < len(snapshot.tasks) <= limit:
        raise Blocked("empty or oversized task inventory")
    if not isinstance(snapshot.data, dict):
        raise Blocked("invalid DON dynamic data")
    tasks = {}
    for task in snapshot.tasks:
        if not isinstance(task, Task) or not _text(task.id) or not _text(task.revision):
            raise Blocked("invalid task identity or revision")
        if task.id in tasks or not isinstance(task.data, dict):
            raise Blocked("duplicate task or invalid dynamic data")
        for values in (task.requires, task.functions, task.gates):
            if (not isinstance(values, tuple) or any(not _text(v) for v in values)
                    or len(set(values)) != len(values)):
                raise Blocked("invalid task inventory fields")
        if not task.gates or any(n not in catalog["functions"] for n in task.functions):
            raise Blocked("missing gate or unknown canonical Function")
        if "active-task" in task.functions:
            raise Blocked("recursive ActiveTask dispatch")
        tasks[task.id] = task
    if any(dep not in tasks for t in tasks.values() for dep in t.requires):
        raise Blocked("missing prerequisite task")
    sequence, complete = [], set()
    while len(sequence) < len(tasks):
        ready = sorted(t.id for t in tasks.values()
                       if t.id not in complete and set(t.requires) <= complete)
        if not ready:
            raise Blocked("cyclic task dependencies")
        for key in ready:
            sequence.append(tasks[key])
            complete.add(key)
    return tuple(sequence)

def fingerprint(snapshot):
    # All dynamic snapshot fields are covered; dictionary insertion order is inert.
    body = asdict(snapshot)
    body["tasks"] = sorted(body["tasks"], key=lambda task: task["id"])
    try:
        encoded = json.dumps(body, sort_keys=True, allow_nan=False,
                             ensure_ascii=False, separators=(",", ":"))
    except (ValueError, TypeError):
        raise Blocked("invalid dynamic snapshot data") from None
    return sha256(encoded.encode()).hexdigest()

class DON:
    """Highest-level task-local data object; inherits the existing initializer model.

    Keep the complete catalog and initialization record, not a copied subset of
    their schema. New dynamic fields are retained without redeclaring the learner,
    KARMA, dependency graph, configuration or evidence structures.
    """
    def __init__(self, catalog, plan):
        self.catalog = deepcopy(catalog)
        self.plan = deepcopy(plan)
        self.run_id = self.plan["run_id"]
        self.snapshot = None
        self.events = []

    def discover(self, adapter, limit):
        if adapter.cancelled() is not False:
            raise Blocked("cancelled")
        snapshot = deepcopy(adapter.discover())
        sequence = ordered(snapshot, self.catalog, limit)
        fingerprint(snapshot)
        self.snapshot = snapshot
        return snapshot, sequence

    def authorize(self, adapter, task, snapshot):
        if adapter.cancelled() is not False:
            raise Blocked("cancelled")
        if adapter.authorize(deepcopy(task), deepcopy(snapshot)) is not True:
            raise Blocked("task outside authorized scope")
        if SHARED.karma_review(adapter.karma(deepcopy(task), deepcopy(snapshot)))["status"] != "PASS":
            raise Blocked("KARMA review not passed")

class _ScopedW:
    """Use W's original gates and evidence; check parent scope before callbacks."""
    def __init__(self, owner, host, task, snapshot, delegate):
        self.owner, self.host, self.task, self.snapshot, self.delegate = owner, host, task, snapshot, delegate
    def _check(self):
        self.owner.authorize(self.host, self.task, self.snapshot)
    def discover(self):
        self._check()
        result = self.delegate.discover()
        if not isinstance(result, W.Snapshot) or set(g.id for g in result.gates) != set(self.task.gates):
            raise Blocked("task gate inventory changed")
        return result
    def cancelled(self):
        return self.host.cancelled() is not False or self.delegate.cancelled() is not False
    def authorize(self, gate):
        self._check()
        return self.delegate.authorize(gate)
    def complete100(self, gate, revision):
        self._check()
        return self.delegate.complete100(gate, revision)
    def fixall(self, gate, assessment):
        self._check()
        return self.delegate.fixall(gate, assessment)
    def reviews(self, revision):
        self._check()
        return self.delegate.reviews(revision)

class ActiveTask(DON):
    """A / AT: bounded traversal, actual W results, independent hierarchy review."""
    def run(self, adapter, *, max_rounds=5, max_tasks=256, max_gate_rounds=5):
        for value, maximum in ((max_rounds, 20), (max_tasks, 1024), (max_gate_rounds, 20)):
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError("invalid execution budget")
        if _ACTIVE.get():
            raise Blocked("recursive ActiveTask invocation")
        flag = _ACTIVE.set(True)
        self.events = []
        pending, round_no, graph_hash = [], 0, None
        def result(status, reason=None, terminal=None):
            return {"status": status, "reason": reason, "run_id": self.run_id,
                    "rounds": round_no, "graph_digest": graph_hash,
                    "pending": pending, "events": deepcopy(self.events), "terminal": terminal}
        try:
            if self.plan["status"] != "PLANNED" or self.catalog["unresolved_collisions"]:
                raise Blocked("initialization or canonical identity repair unresolved")
            for round_no in range(1, max_rounds + 1):
                snap, tasks = self.discover(adapter, max_tasks)
                graph_hash = fingerprint(snap)
                pending = [task.id for task in tasks]
                for task in tasks:
                    self.authorize(adapter, task, snap)
                changed = False
                task_review_ids = set()
                for task in tasks:
                    self.authorize(adapter, task, snap)
                    current, _ = self.discover(adapter, max_tasks)
                    if fingerprint(current) != graph_hash:
                        changed = True
                        break
                    delegate = adapter.task_adapter(deepcopy(task), deepcopy(snap))
                    scoped = _ScopedW(self, adapter, task, snap, delegate)
                    if scoped.discover().revision != task.revision:
                        raise Blocked("task revision mismatch")
                    report = W.run_w(scoped, max_rounds=max_gate_rounds)
                    self.events.append({"task": task.id, "status": report["status"],
                                        "revision": report["revision"], "graph_digest": graph_hash,
                                        "w": report})
                    current, _ = self.discover(adapter, max_tasks)
                    if fingerprint(current) != graph_hash:
                        changed = True
                        break
                    if (report["status"] != "VERIFIED" or report["revision"] != task.revision
                            or report["unresolved"] or report["terminal"]["status"] != "VERIFIED"):
                        return result("BLOCKED", "task gate verification incomplete")
                    task_review_ids.update(report["terminal"]["review_ids"])
                    pending.remove(task.id)
                if changed:
                    continue
                # Separate final hierarchy reviews must attest to the entire graph,
                # including exact revisions and dynamic data, not merely task totals.
                terminal = SHARED.completion(graph_hash, adapter.reviews(deepcopy(snap), graph_hash))
                if terminal["status"] == "VERIFIED" and task_review_ids.intersection(terminal["review_ids"]):
                    return result("BLOCKED", "hierarchy reviews must be distinct from task reviews")
                current, _ = self.discover(adapter, max_tasks)
                if fingerprint(current) != graph_hash:
                    continue
                for task in tasks:
                    self.authorize(adapter, task, snap)
                current, _ = self.discover(adapter, max_tasks)
                if fingerprint(current) != graph_hash:
                    continue
                if terminal["status"] == "VERIFIED":
                    return result("VERIFIED", terminal=terminal)
                return result("BLOCKED", "independent hierarchy reviews incomplete", terminal)
            # The final discovered inventory may differ from all prior evidence.
            if self.snapshot is not None:
                pending = [t.id for t in self.snapshot.tasks]
            return result("BLOCKED", "round budget exhausted with changing task graph")
        except Blocked as exc:
            return result("BLOCKED", str(exc))
        except Exception:
            return result("BLOCKED", "host adapter failed")
        finally:
            _ACTIVE.reset(flag)
