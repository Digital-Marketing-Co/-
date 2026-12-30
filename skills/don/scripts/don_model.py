"""DON: shared task-local catalog and bounded active-task graph, not a dispatcher."""
from __future__ import annotations

from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import hashlib
import heapq
import json

ROOT = Path(__file__).resolve().parents[3]
_spec = spec_from_file_location("don_canonical_initializer", ROOT / "skills/qa-universal/scripts/adaptive_initializer.py")
_shared = module_from_spec(_spec)
_spec.loader.exec_module(_shared)

VERSION = "1.0.0"
PRIORITY = {"FAILED": 0, "UNVERIFIED": 1, "PENDING": 2, "READY": 3}
STATES = frozenset(("PASS", "FAIL", "BLOCKED", "NOT_TESTED", "NOT_APPLICABLE"))
PROTECTED = ("authorization", "privacy", "security", "KARMA", "accessibility",
             "QA", "VQA", "COMPLETE100", "provider_required_checks", "cost_limits")
MAX_TASKS = 1024
FUNCTIONS_REPOSITORY = "https://github.com/Digital-Marketing-Co/-"
APP_REPOSITORY = "https://github.com/Digital-Marketing-Co/1"
PRODUCTION_DOMAIN = "https://WebDevelopment.tv"
PRODUCTION_BRANCH = "main"


@dataclass(frozen=True)
class Task:
    id: str
    function: str
    scope: str
    revision: str
    requires: tuple[str, ...] = ()
    condition: str = "UNVERIFIED"
    repository_status: str = "NOT_TESTED"
    runtime_status: str = "NOT_TESTED"
    recovery_404: str = "NOT_APPLICABLE"
    bottleneck: str = "NOT_APPLICABLE"


def _text(x):
    return isinstance(x, str) and 0 < len(x.strip()) <= 1024 and x == x.strip()


def catalog_model(root=ROOT):
    """Read the actual current catalog, preserving legacy case/alias distinctions."""
    catalog = _shared.registry(root)
    serialized = json.dumps(catalog, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return {"version": VERSION, "catalog": catalog,
            "catalog_sha256": hashlib.sha256(serialized.encode()).hexdigest(),
            "case_collision_status": "BLOCKED" if catalog["unresolved_collisions"] else "RESOLVED_COMPATIBILITY",
            "protected": PROTECTED, "execution": "NOT_EXECUTED",
            "anchors": {"functions": FUNCTIONS_REPOSITORY, "app_repository": APP_REPOSITORY,
                        "production_domain": PRODUCTION_DOMAIN, "production_branch": PRODUCTION_BRANCH,
                        "declared_vercel_project": "webdevelopment-tv",
                        "project_mapping": "PROVIDER_VERIFICATION_REQUIRED",
                        "unauthorized_charges": False},
            "sentinel": "PROPOSED_UNLESS_HOST_VERIFIED"}


def ordered_tasks(tasks, model, *, max_tasks=256):
    """Validate each exact task and scope; topologically prioritize unresolved work."""
    if type(max_tasks) is not int or not 1 <= max_tasks <= MAX_TASKS:
        raise ValueError("invalid task limit")
    if model.get("case_collision_status") != "RESOLVED_COMPATIBILITY":
        raise ValueError("unresolved canonical identity collision")
    if not isinstance(tasks, tuple) or not 0 < len(tasks) <= max_tasks:
        raise ValueError("empty or oversized task inventory")
    catalog = model["catalog"]
    by_id, scopes = {}, set()
    for task in tasks:
        if not isinstance(task, Task) or not all(_text(x) for x in
                (task.id, task.function, task.scope, task.revision)):
            raise ValueError("invalid task identity")
        if (task.id in by_id or task.scope in scopes or not isinstance(task.requires, tuple)
                or not all(_text(x) for x in task.requires)
                or len(set(task.requires)) != len(task.requires)):
            raise ValueError("duplicate task, scope or prerequisite")
        if (task.condition not in PRIORITY or any(x not in STATES for x in
                (task.repository_status, task.runtime_status, task.recovery_404, task.bottleneck))):
            raise ValueError("invalid task observation")
        # A task uses an exact resolved Function identity; legacy modes remain
        # distinct; the initializer owns their aliases and companion contracts.
        if task.function not in catalog["functions"] or task.function in ("a", "don"):
            raise ValueError("unknown or recursive task Function")
        by_id[task.id] = task
        scopes.add(task.scope)
    if any(dep not in by_id for t in tasks for dep in t.requires):
        raise ValueError("missing task prerequisite")
    successors = {k: [] for k in by_id}
    remaining = {t.id: len(t.requires) for t in tasks}
    for task in tasks:
        for dep in task.requires:
            successors[dep].append(task.id)
    def priority(task):
        observations = (task.repository_status, task.runtime_status, task.recovery_404, task.bottleneck)
        if any(x in ("FAIL", "BLOCKED") for x in observations):
            return PRIORITY["FAILED"]
        if "NOT_TESTED" in observations:
            return min(PRIORITY["UNVERIFIED"], PRIORITY[task.condition])
        return PRIORITY[task.condition]
    queue = [(priority(t), t.id) for t in tasks if not remaining[t.id]]
    heapq.heapify(queue)
    ordered = []
    while queue:
        _, key = heapq.heappop(queue)
        ordered.append(by_id[key])
        for next_id in successors[key]:
            remaining[next_id] -= 1
            if not remaining[next_id]:
                heapq.heappush(queue, (priority(by_id[next_id]), next_id))
    if len(ordered) != len(tasks):
        raise ValueError("cyclic task prerequisites")
    return tuple(ordered)
