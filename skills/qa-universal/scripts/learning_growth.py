"""Approved structured data intake, coverage planning, and capability evidence."""
from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import re
from pathlib import Path

VERSION = "1.0.0"
MAX_RECORDS = 5000
MAX_CAPABILITIES = 256
TASKS = ("general", "research", "document", "software", "data", "image",
         "audio", "video", "deployment", "accessibility")
ORIGINS = ("approved-feedback", "licensed-public", "synthetic-fixture")
MODELS = ("qa-logistic-learner", "qa-feedforward-candidate")
RECORD_KEYS = frozenset(("sample_id", "project", "task_class", "origin",
                         "approved", "accepted", "scores", "gates"))
CAPABILITY_KEYS = frozenset(("id", "state", "evidence_sha256", "authorized", "zero_cost"))
STATES = ("AVAILABLE", "BLOCKED", "UNAVAILABLE", "UNKNOWN", "NOT_APPLICABLE")
HERE = Path(__file__).resolve().parent
CATALOG = HERE.parent / "assets" / "learning-capabilities.json"
HEX = re.compile(r"[0-9a-f]{64}\Z")
IDENT = re.compile(r"[a-z][a-z0-9-]{0,79}\Z")
_spec = spec_from_file_location("growth_quality_baseline", HERE / "quality_optimizer.py")
_baseline = module_from_spec(_spec)
_spec.loader.exec_module(_baseline)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def _opaque(value):
    return isinstance(value, str) and bool(HEX.fullmatch(value))


def _identifier(value):
    return isinstance(value, str) and bool(IDENT.fullmatch(value))


def capability_catalog():
    """Read public descriptions; inclusion is not evidence of runtime access."""
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    groups = data["groups"]
    if data["schema_version"] != 1 or not isinstance(groups, list):
        raise ValueError("invalid capability catalog")
    entries = {}
    group_ids = set()
    for group in groups:
        gid, kind = group["id"], group["kind"]
        if not _identifier(gid) or gid in group_ids or kind not in (
                "method-reference", "documented-product", "local-reference"):
            raise ValueError("invalid capability group")
        group_ids.add(gid)
        for identifier in group["entries"]:
            if not _identifier(identifier) or identifier in entries:
                raise ValueError("duplicate or invalid capability identifier")
            entries[identifier] = {"group": gid, "kind": kind}
    if not entries or len(entries) > MAX_CAPABILITIES:
        raise ValueError("invalid capability inventory size")
    return data, entries


def capability_snapshot(declarations=None):
    """Only a trusted host can supply observed permission and cost evidence."""
    data, entries = capability_catalog()
    declarations = [] if declarations is None else declarations
    if not isinstance(declarations, (list, tuple)) or len(declarations) > MAX_CAPABILITIES:
        raise ValueError("invalid capability declarations")
    observed = {}
    for d in declarations:
        if (not isinstance(d, dict) or set(d) != CAPABILITY_KEYS
                or not _identifier(d["id"]) or d["id"] in observed
                or d["state"] not in STATES or type(d["authorized"]) is not bool
                or type(d["zero_cost"]) is not bool
                or not _opaque(d["evidence_sha256"])):
            raise ValueError("invalid or duplicate capability evidence")
        state = d["state"]
        if state == "AVAILABLE" and not (d["authorized"] and d["zero_cost"]):
            state = "BLOCKED"
        observed[d["id"]] = state
    return {"catalog_version": data["catalog_version"], "groups": len(data["groups"]),
            "catalog_entries": len(entries), "host_observations": len(observed),
            "available": sum(state == "AVAILABLE" for state in observed.values()),
            "observed_states": dict(sorted(observed.items())),
            "unobserved_catalog_entries": len(set(entries) - set(observed)),
            "discovered_host_entries": len(set(observed) - set(entries)),
            "automatic_activation": False}


def _record(row):
    # No free-form evidence, raw conversation, media, personal data or credentials.
    if (not isinstance(row, dict) or set(row) != RECORD_KEYS
            or not _opaque(row["sample_id"]) or not _opaque(row["project"])
            or row["task_class"] not in TASKS or row["origin"] not in ORIGINS
            or type(row["approved"]) is not bool
            or type(row["accepted"]) is not int or row["accepted"] not in (0, 1)
            or not isinstance(row["scores"], dict) or not isinstance(row["gates"], dict)
            or set(row["scores"]) != set(_baseline.FEATURES)
            or set(row["gates"]) != set(_baseline.GATES)
            or any(type(v) is not bool for v in row["gates"].values())):
        raise ValueError("invalid structured learning record")
    _baseline.vector(row)
    return row


def review_records(records, *, task_class="general", synthetic=False):
    """Return approved, unique cohort rows and a non-identifying coverage summary."""
    if task_class not in TASKS or type(synthetic) is not bool:
        raise ValueError("invalid task cohort")
    if not isinstance(records, (list, tuple)) or len(records) > MAX_RECORDS:
        raise ValueError("invalid learning inventory size")
    groups = defaultdict(dict)
    counts = Counter()
    for raw in records:
        if not isinstance(raw, dict):
            raise ValueError("invalid learning record")
        if raw.get("approved") is not True:
            counts["unapproved"] += 1
            continue
        row = _record(raw)
        # Group by the opaque source-observation ID before any cohort filtering.
        # A conflict across tasks or project groups must not enter either split.
        fingerprint = digest(row)
        variants = groups[row["sample_id"]]
        if fingerprint in variants:
            counts["duplicate_observations"] += 1
        variants[fingerprint] = row

    clean = []
    for sample, variants in sorted(groups.items()):
        if len(variants) != 1:
            counts["conflicting_observations"] += 1
            continue
        row = next(iter(variants.values()))
        if row["task_class"] != task_class:
            counts["other_task"] += 1
            continue
        if (row["origin"] == "synthetic-fixture") != synthetic:
            counts["excluded_origin"] += 1
            continue
        if not _baseline.eligible(row):
            counts["failed_gate"] += 1
            continue
        # Existing learners accept this normalized numeric schema.
        clean.append({"project":row["project"], "accepted":row["accepted"],
                      "approved":True, "scores":dict(row["scores"]),
                      "gates":dict(row["gates"])})

    project_ids = sorted({r["project"] for r in clean},
                         key=lambda p: sha256(p.encode()).hexdigest())
    held = set(project_ids[:max(2, len(project_ids)//4)])
    train = [r for r in clean if r["project"] not in held]
    test = [r for r in clean if r["project"] in held]
    train_labels = Counter(r["accepted"] for r in train)
    test_labels = Counter(r["accepted"] for r in test)
    labels = Counter(r["accepted"] for r in clean)
    gaps = []
    if len(project_ids) < 10:
        gaps.append({"id":"independent-projects", "missing":10-len(project_ids)})
    if len(clean) < 40:
        gaps.append({"id":"approved-observations", "missing":40-len(clean)})
    if len(test) < 8:
        gaps.append({"id":"held-out-observations", "missing":8-len(test)})
    for name, label_counts in (("train", train_labels), ("holdout", test_labels)):
        for label in (0, 1):
            if label_counts[label] == 0:
                gaps.append({"id":name+"-label-"+str(label), "missing":1})
    # Feature ranges are a coverage hint, not a requirement that every task
    # manufacture low-quality outcomes. Request genuine reviewed observations only.
    feature_coverage = {}
    for feature in _baseline.FEATURES:
        bins = Counter(min(2, int(r["scores"][feature]*3/10)) for r in clean)
        feature_coverage[feature] = [bins[i] for i in range(3)]
    ready = not gaps
    coverage_hints = [{"id": feature+"-bin-"+str(index), "observations": count}
                      for feature, bins in feature_coverage.items()
                      for index, count in enumerate(bins) if count == 0]
    summary = {"version":VERSION,"task_class":task_class,"synthetic":synthetic,
               "submitted":len(records),"eligible_unique":len(clean),
               "excluded":dict(sorted(counts.items())),
               "projects":len(project_ids),"train_projects":len(project_ids)-len(held),
               "holdout_projects":len(held),"train_records":len(train),
               "holdout_records":len(test),
               "labels":{"0":labels[0],"1":labels[1]},
               "feature_bins":feature_coverage,"priority_gaps":gaps,"coverage_hints":coverage_hints,
               "dataset_sha256":digest(clean),
               "models":{name:{"eligible_for_review":ready, "shared_pool":True}
                         for name in MODELS},
               "training_started":False,"auto_promote":False}
    return clean, summary


def plan(records=None, *, task_class="general", capabilities=None, karma_pass=False):
    """Per-run review only. Do not inspect supplied datasets without KARMA approval."""
    if type(karma_pass) is not bool:
        raise ValueError("KARMA verdict must be boolean")
    observed = capability_snapshot(capabilities)
    blocked = records is not None and not karma_pass
    _, summary = review_records([] if records is None or blocked else records, task_class=task_class)
    return {"status":"DETERMINISTIC_BASELINE","paid_inference":False,
            "data_review":"KARMA_REQUIRED" if blocked else "REVIEWED" if records is not None else "NO_DATA_SUPPLIED",
            "growth":summary,"capabilities":observed}


def evaluate_candidate(records, *, model, task_class="general", synthetic=False,
                       training_authorized=False, karma_pass=False):
    """Explicit offline evaluation; existing trainers remain authoritative."""
    if training_authorized is not True or karma_pass is not True:
        return {"status":"BLOCKED","reason":"APPROVAL_AND_KARMA_REQUIRED","training_started":False}
    if model not in MODELS:
        raise ValueError("unknown learning model")
    rows, summary = review_records(records, task_class=task_class, synthetic=synthetic)
    if not summary["models"][model]["eligible_for_review"]:
        return {"status":"BASELINE_ONLY","training_started":False,"growth":summary}
    if model == "qa-logistic-learner":
        result = _baseline.train(rows)
    else:
        # The existing learner imports its sibling quality_optimizer. Standard
        # script/module invocation provides that directory on the import path.
        import adaptive_learning
        result = adaptive_learning.evaluate(rows)
    # Keep trained weights private and out of shared run status / public logs.
    # The existing reviewed model lane owns candidate persistence and promotion.
    metrics = {k:v for k,v in result.items() if k not in ("weights", "bias")}
    return {"status":result["status"],"training_started":True,"synthetic":synthetic,
            "growth":summary,"metrics":metrics,"auto_promote":False,"runtime_enabled":False}
