#!/usr/bin/env python3
"""Repository-wide, offline Function initialization. Planning only; no dispatch."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
import uuid
from collections import defaultdict
from pathlib import Path

VERSION = "3.0.0"
ROOT = Path(__file__).resolve().parents[3]
NAME = re.compile(r"(?m)^name:[ \t]*(?:'([^'\n]+)'|\"([^\"\n]+)\"|([^\s#]+))[ \t]*$")
IDENT = re.compile(r"(?:[A-Za-z0-9][A-Za-z0-9_-]*|🎨)\Z")
COMMAND = re.compile(r"\s*([/@]?)([A-Za-z0-9][A-Za-z0-9_-]*|🎨)(?=\s|\{|$|×)")
# The checked legacy contracts establish these shortcuts. Registry entries override
# nothing: conflicts fail, rather than allowing an alias to shadow a canonical name.
SHORTCUTS = {"p": "proceed", "d": "disabled", "g": "god", "gs": "GENIUS",
             "genius-wrap": "genius", "genius-refine": "GENIUS", "f": "final",
             "c": "Complete", "complete100": "Complete", "w": "work",
             "fixall": "fa", "qa": "qa-universal", "4629": "perfect"}
COLLISIONS = {"god": ("god", "God"), "final": ("final", "Final"),
              "genius": ("genius", "GENIUS")}
STAGES = ("INPUT", "SEMANTIC_ANALYSIS", "FUNCTION_DISCOVERY", "ADAPTIVE_CONFIGURATION",
          "KARMA", "OPTIMIZE100", "EXECUTION", "QA", "VQA", "FIXALL", "COMPLETE100",
          "VERIFIED_OUTPUT")
KARMA_DIMENSIONS = ("life", "harm_prevention", "factual_integrity", "accessibility",
                    "privacy_security", "dignity", "social_benefit", "environment",
                    "unintended_consequences")
HARD_GATES = ("correctness", "evidence", "safety", "accessibility", "scope",
              "output_validity", "privacy", "artifact_persistence")
KINDS = {"slider", "toggle", "choice", "device", "orientation", "preview", "text", "advanced"}
STATUSES = {"PASS", "FAIL", "BLOCKED", "NOT_TESTED", "NOT_APPLICABLE"}
SEMANTIC_CANDIDATES = (
    (r"\b(?:report|research|monograph|citation|bibliography)\b", ("qa-universal",)),
    (r"\b(?:equation|formula|mathematical|derivation)\b", ("itqe", "latex")),
    (r"\b(?:wallpaper|parallax|gyroscope|depth map)\b", ("parallax",)),
    (r"\b(?:app|website|web application|deploy)\b", ("pe", "ve")),
    (r"\b(?:compress|compression)\b", ("compression",)),
)
# Specialized adapters may supply further declarative fields. These defaults do
# not infer consent, mandate a UI, or imply sensor/render support.
DEFAULT_FIELDS = {"parallax": (
    {"id": "orientation", "kind": "orientation", "label": "Orientation",
     "choices": ["portrait", "landscape", "both"], "default": "both", "material": True},
    {"id": "motion", "kind": "toggle", "label": "Interactive motion",
     "default": True, "material": True},
)}

def normalize(identifier):
    if not isinstance(identifier, str):
        raise ValueError("identifier must be text")
    if identifier.startswith(("/", "@")):
        identifier = identifier[1:]
    if not IDENT.fullmatch(identifier):
        raise ValueError("invalid identifier")
    return identifier.casefold()

def _declared_aliases(frontmatter):
    """Read the repository's simple scalar, flow-list, and block-list alias syntax."""
    values = []
    lines = frontmatter.splitlines()
    for index, line in enumerate(lines):
        m = re.fullmatch(r"(\s*)(aliases|flag):[ \t]*(.*)", line)
        if not m:
            continue
        body = m.group(3).strip()
        if m.group(2) == "flag":
            values.append(body.strip("'\""))
        elif body.startswith("[") and body.endswith("]"):
            values.extend(x.strip().strip("'\"") for x in next(csv.reader([body[1:-1]], skipinitialspace=True)))
        elif not body:
            indent = len(m.group(1))
            for item in lines[index+1:]:
                block = re.fullmatch(r"(\s*)-\s+(.+)", item)
                if not block or len(block.group(1)) < indent:
                    break
                values.append(block.group(2).strip().strip("'\""))
        else:
            raise ValueError("unrecognized alias declaration")
    return values

def _manifest(path):
    data = path.read_bytes()
    parts = data.decode("utf-8").split("---", 2)
    if len(parts) != 3 or parts[0].strip():
        raise ValueError(f"invalid frontmatter: {path.name}")
    match = NAME.search(parts[1])
    if not match:
        raise ValueError(f"missing canonical name: {path.name}")
    name = next(x for x in match.groups() if x is not None)
    normalize(name)
    return name, hashlib.sha256(data).hexdigest(), _declared_aliases(parts[1])

def registry(root=ROOT):
    """Discover every current definition; hash independently of directory casing."""
    root = Path(root).resolve()
    by_key, names, engines, declared_aliases = defaultdict(list), {}, {}, []
    for folder, filename in (("skills", "SKILL.md"), ("engines", "ENGINE.md")):
        for path in sorted((root / folder).rglob(filename)):
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                raise ValueError("unsafe manifest path")
            name, digest, declared = _manifest(path)
            record = {"name": name, "path": path.relative_to(root).as_posix(), "sha256": digest}
            if folder == "engines":
                if name in engines:
                    raise ValueError(f"duplicate engine identity: {name}")
                engines[name] = record
            else:
                if name in names:
                    raise ValueError(f"duplicate Function identity: {name}")
                names[name] = record
                by_key[normalize(name)].append(name)
                declared_aliases.extend((alias, name) for alias in declared)
    alias_path = root / "skills/alias/aliases.json"
    raw_aliases = {}
    if alias_path.is_file():
        raw_aliases = json.loads(alias_path.read_text(encoding="utf-8"))["aliases"]
    aliases = {}
    for alias, target in list(SHORTCUTS.items()) + list(raw_aliases.items()) + declared_aliases:
        key = normalize(alias)
        if target not in names:
            # Partial installed inventories must not invent a target.
            if alias in raw_aliases:
                raise ValueError(f"unresolved registry alias: {key}")
            continue
        # Equivalent legacy Final/God entries are shared references; GENIUS remains
        # a distinct mode and is not collapsed through an implicit alias.
        family = target.casefold()
        if family in ("god","final") and set(by_key.get(family, ())) == set(COLLISIONS[family]):
            target = COLLISIONS[family][0]
        if key in aliases and aliases[key] != target:
            raise ValueError(f"alias collision: {key}")
        if key in by_key and target not in by_key[key] and (key, target) != ("4629", "perfect"):
            raise ValueError(f"alias shadows canonical identity: {key}")
        aliases[key] = target
    unresolved = {}
    known_collisions = {}
    for key, values in by_key.items():
        if len(values) > 1:
            if set(values) == set(COLLISIONS.get(key, ())):
                known_collisions[key] = list(COLLISIONS[key])
            else:
                unresolved[key] = sorted(values)
    return {"version": VERSION, "functions": names, "engines": engines,
            "keys": dict(by_key), "aliases": aliases, "known_collisions": known_collisions,
            "unresolved_collisions": unresolved}

def resolve(identifier, catalog, *, context="single", payload="", genius_mode=None, expansion_mode=None):
    key = normalize(identifier)
    if key == "e" and all(name in catalog["functions"] for name in ("expound", "exhaustive")):
        if expansion_mode not in (None, "expound", "exhaustive"):
            raise ValueError("invalid expansion mode")
        if expansion_mode is None:
            return {"status": "NEEDS_INPUT", "choices": ["expound", "exhaustive"], "field": "expansion_mode"}
        key = expansion_mode
    if key == "optimize100":
        return {"status": "POLICY", "stage": "OPTIMIZE100"}
    if key in catalog["unresolved_collisions"]:
        return {"status": "BLOCKED", "choices": catalog["unresolved_collisions"][key]}
    if key == "genius" and key in catalog["known_collisions"]:
        # Both legacy behaviors exist, so casing cannot decide what to execute.
        # Unambiguous aliases preserve exact wrapping and interactive refinement.
        if genius_mode not in (None, "wrap", "refine"):
            raise ValueError("invalid GENIUS mode")
        if genius_mode == "wrap":
            name = "genius"
        elif genius_mode == "refine" or context == "chain" or not payload.strip():
            name = "GENIUS"
        else:
            return {"status": "NEEDS_INPUT", "choices": ["wrap", "refine"], "field": "genius_mode"}
    elif key in catalog["aliases"]:
        name = catalog["aliases"][key]
    elif key in catalog["known_collisions"]:
        name = COLLISIONS[key][0]
    elif key in catalog["keys"]:
        name = catalog["keys"][key][0]
    else:
        return {"status": "NOT_AVAILABLE", "choices": []}
    # Equivalent companion contracts are read once, not executed a second time.
    companions = [x for x in catalog["known_collisions"].get(name.casefold(), [])
                  if x != name and name.casefold() != "genius"]
    if name == "perfect" and "4629" in catalog["functions"]:
        companions.append("4629")
    return {"status": "RESOLVED", "name": name, "path": catalog["functions"][name]["path"],
            "references": [catalog["functions"][x]["path"] for x in companions],
            "engine": catalog["engines"].get(name, {}).get("path")}

def capture(text):
    """Only consume a leading command header; all following code points are data."""
    if not isinstance(text, str):
        raise ValueError("invocation must be text")
    match = COMMAND.match(text)
    if match is None:
        raise ValueError("no leading invocation")
    commands = [match.group(2)]
    end = match.end()
    while True:
        separator = re.match(r"\s*×\s*", text[end:])
        if not separator:
            break
        candidate = COMMAND.match(text, end + separator.end())
        if not candidate:
            break
        commands.append(candidate.group(2))
        end = candidate.end()
    return commands, text[end:]

def _value_valid(field, value):
    kind = field["kind"]
    if kind == "toggle":
        return type(value) is bool
    if kind in ("choice", "device", "orientation"):
        return isinstance(value, str) and value in field.get("choices", [])
    if kind == "slider":
        return (type(value) in (int, float) and math.isfinite(value) and field["min"] <= value <= field["max"])
    if kind == "advanced":
        return isinstance(value, (dict, bool))
    return isinstance(value, str)

def extract_parameters(payload, fields):
    """Read explicit structured parameters without modifying or executing the blob.
    Free prose stays with the host's semantic interpretation; no guessing.
    """
    declared = {f["id"]:f for f in fields if f["kind"] != "preview"}
    candidate = payload.strip()
    values = {}
    # A complete JSON object or a compact comma/newline-separated assignment block
    # is deterministic. Mixed narrative and nested instructions are not parsed.
    if candidate.startswith("{") and candidate.endswith("}"):
        try:
            obj = json.loads(candidate, object_pairs_hook=_unique_object)
        except json.JSONDecodeError:
            candidate = candidate[1:-1].strip()
        else:
            if isinstance(obj, dict):
                return {k:v for k,v in obj.items() if k in declared}
    if not candidate:
        return values
    entries = re.split(r"[,\n]", candidate)
    for entry in entries:
        match = re.fullmatch(r"\s*([a-z][a-z0-9_-]{0,63})\s*[:=]\s*([^,\n]+?)\s*",entry)
        if match is None or match.group(1) not in declared:
            return {}
        key, raw = match.groups()
        if key in values:
            raise ValueError(f"duplicate parameter: {key}")
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            value = raw
        values[key] = value
    return values

def _unique_object(pairs):
    result = {}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate JSON parameter")
        result[key] = value
    return result

def configure(fields, explicit=None, preferences=None, *, request_preview=False):
    """One host-renderable configuration; do not ask for previously known values."""
    explicit, preferences = explicit or {}, preferences or {}
    resolved, questions, previews, seen = {}, [], [], set()
    for raw in fields:
        field = dict(raw)
        field_id, kind = field["id"], field["kind"]
        if not re.fullmatch("[a-z][a-z0-9_-]{0,63}", field_id) or kind not in KINDS:
            raise ValueError("invalid field declaration")
        if field_id in seen:
            raise ValueError(f"duplicate field: {field_id}")
        seen.add(field_id)
        if not isinstance(field.get("label"), str) or not field["label"].strip():
            raise ValueError("field label required")
        if kind == "slider":
            if not all(type(field.get(k)) in (int, float) and math.isfinite(field[k]) for k in ("min","max","step")) or not (field["min"] < field["max"] and field["step"] > 0):
                raise ValueError("invalid slider range")
        if kind in ("choice", "orientation", "device"):
            choices = field.get("choices", [])
            if not choices or any(not isinstance(v,str) for v in choices) or len(set(choices)) != len(choices):
                raise ValueError("invalid choices")
        if kind == "preview":
            if request_preview:
                previews.append(field)
            continue
        for source, values in (("explicit", explicit), ("confirmed_preference", preferences),
                               ("default", {"default": field["default"]} if "default" in field else {})):
            key = "default" if source == "default" else field_id
            if key not in values:
                continue
            value = values[key]
            if not _value_valid(field, value):
                if source != "explicit":
                    continue
                raise ValueError(f"invalid explicit value: {field_id}")
            resolved[field_id] = {"value": value, "source": source}
            break
        else:
            if field.get("material") is True or field.get("required") is True:
                questions.append(field)
    if set(explicit) - seen:
        raise ValueError("explicit value refers to an undeclared field")
    return {"interactive": bool(questions or previews), "resolved": resolved,
            "questions": questions, "previews": previews, "fallback": "plain-text",
            "single_surface": True}

def _dedup_suggestions(payload, catalog, selected):
    found = []
    for pattern, candidates in SEMANTIC_CANDIDATES:
        if re.search(pattern, payload, re.I):
            for name in candidates:
                if name in catalog["functions"] and name not in selected and name not in found:
                    found.append(name)
    return found

def karma_review(findings=None):
    """Unknown input is not favorable evidence; the host supplies actual findings."""
    supplied = findings or {}
    if set(supplied) - set(KARMA_DIMENSIONS):
        raise ValueError("unknown KARMA dimension")
    reviewed = {}
    for name in KARMA_DIMENSIONS:
        entry = supplied.get(name, {"status": "NOT_TESTED"})
        if not isinstance(entry, dict) or entry.get("status") not in STATUSES:
            raise ValueError(f"invalid KARMA finding: {name}")
        reviewed[name] = entry["status"]
        # Evidence stays in task-local records, rather than logging private descriptions.
        if entry["status"] in ("PASS", "NOT_APPLICABLE") and not entry.get("evidence"):
            raise ValueError(f"evidence required: {name}")
    status = ("BLOCKED" if any(s in ("FAIL", "BLOCKED") for s in reviewed.values())
              else "REVIEW_REQUIRED" if "NOT_TESTED" in reviewed.values() else "PASS")
    return {"status": status, "dimensions": reviewed, "authorized_action": False}

def dependency_plan(selected, catalog, declared=None):
    """Only host-declared dependencies and known specialist requirements; cycle-safe."""
    edges = {}
    declared = declared or {}
    for key in declared:
        if key not in catalog["functions"]:
            raise ValueError(f"unknown dependency owner: {key}")
    def visit(name, stack=()):
        if name in stack:
            raise ValueError("dependency cycle")
        if name not in catalog["functions"]:
            raise ValueError(f"missing dependency: {name}")
        if name in edges:
            return
        deps = list(dict.fromkeys(declared.get(name, ())))
        # Do not force artwork for mathematical, data, or maintenance requests.
        if name == "latex" and "itqe" in selected and "itqe" not in deps:
            deps.append("itqe")
        for dep in deps:
            visit(dep, (*stack, name))
        edges[name] = deps
    for name in selected:
        visit(name)
    return {"execution_order": list(edges), "edges": edges}

def initialize(text, catalog, *, fields=None, explicit=None, preferences=None,
               genius_mode=None, expansion_mode=None, request_preview=False, findings=None, run_id=None,
               dependencies=None, learning_records=None, learning_task="general",
               capability_evidence=None):
    """Return a task-local plan; no network, execution, save, or model inference."""
    commands, payload = capture(text)
    explicit = dict(explicit or {})
    preferences = dict(preferences or {})
    if "genius_mode" in explicit:
        chosen = explicit.pop("genius_mode")
        if genius_mode is not None and chosen != genius_mode:
            raise ValueError("conflicting GENIUS modes")
        genius_mode = chosen
    if "expansion_mode" in explicit:
        chosen = explicit.pop("expansion_mode")
        if expansion_mode is not None and chosen != expansion_mode:
            raise ValueError("conflicting expansion modes")
        expansion_mode = chosen
    mode_fields = [{"id":"genius_mode","kind":"choice"},{"id":"expansion_mode","kind":"choice"}]
    if genius_mode is None and expansion_mode is None:
        modes = extract_parameters(payload, mode_fields) if any(normalize(c) in ("genius","e") for c in commands) else {}
        genius_mode = modes.get("genius_mode")
        expansion_mode = modes.get("expansion_mode")
    hits = [resolve(name, catalog, context="chain" if len(commands)>1 else "single",
                    payload=payload, genius_mode=genius_mode,
                    expansion_mode=expansion_mode) for name in commands]
    selected = list(dict.fromkeys(x["name"] for x in hits if x["status"] == "RESOLVED"))
    declarations = []
    if fields is None:
        for name in selected:
            declarations.extend(DEFAULT_FIELDS.get(name, ()))
    else:
        declarations = list(fields)
    if any(h.get("field") == "genius_mode" for h in hits):
        declarations.append({"id": "genius_mode", "kind": "choice",
                             "label": "GENIUS: wrap exact text or refine output?",
                             "choices": ["wrap","refine"], "required": True})
    if any(h.get("field") == "expansion_mode" for h in hits):
        declarations.append({"id":"expansion_mode","kind":"choice","label":"Expand content or validate exhaustive coverage?",
                             "choices":["expound","exhaustive"],"required":True})
    if "genius" not in selected:  # Exact prompt wrapper never interprets supplied text.
        parsed = extract_parameters(payload, declarations)
        for key,value in parsed.items():
            if key in explicit and explicit[key] != value:
                raise ValueError(f"conflicting explicit parameter: {key}")
            explicit.setdefault(key,value)
    config = configure(declarations, explicit, preferences, request_preview=request_preview)
    # A GENIUS selection is consumed on re-initialization, not silently dispatched.
    review = karma_review(findings)
    unavailable = [x for x in hits if x["status"] not in ("RESOLVED", "NEEDS_INPUT", "POLICY")]
    pending = any(x["status"] == "NEEDS_INPUT" for x in hits)
    status = ("BLOCKED" if unavailable or review["status"] == "BLOCKED"
              else "NEEDS_INPUT" if config["questions"] or pending
              else "PLANNED")
    rid = str(uuid.UUID(run_id)) if run_id else str(uuid.uuid4())
    # One task-local extension for every caller, never a second dispatch or trainer.
    from importlib.util import spec_from_file_location, module_from_spec
    spec = spec_from_file_location("canonical_learning_growth", Path(__file__).parent / "learning_growth.py")
    growth = module_from_spec(spec)
    spec.loader.exec_module(growth)
    learning = growth.plan(learning_records, task_class=learning_task,
                           capabilities=capability_evidence,
                           karma_pass=review["status"] == "PASS" and status == "PLANNED"
                           and "genius" not in selected)
    return {"version": VERSION, "run_id": rid, "status": status,
            "commands": commands, "payload": payload, "resolved": hits,
            "selected_functions": selected, "dependency_plan": dependency_plan(selected, catalog, dependencies),
            "suggested_functions": [] if "genius" in selected else _dedup_suggestions(payload, catalog, selected),
            "configuration": config, "karma": review, "stages": list(STAGES),
            "learning": learning,
            "executed": False}

def completion(revision, passes):
    """Revision-bound final verification; never let scores substitute for hard gates."""
    if not isinstance(revision, str) or not revision.strip():
        raise ValueError("revision required")
    if not isinstance(passes, list) or len(passes) < 2:
        return {"status": "BLOCKED", "reason": "two complete reviews required"}
    final = passes[-2:]
    if not all(isinstance(p, dict) and isinstance(p.get("gates"), dict) for p in final):
        return {"status": "BLOCKED", "reason": "malformed review evidence"}
    ids = [p.get("review_id") for p in final]
    if not all(isinstance(x,str) and x.strip() for x in ids) or len(set(ids)) != 2:
        return {"status": "BLOCKED", "reason": "distinct review identifiers required"}
    for review in final:
        if review.get("revision") != revision:
            return {"status": "BLOCKED", "reason": "stale review revision"}
        for key in (*HARD_GATES, "functional_qa", "visual_qa", *KARMA_DIMENSIONS):
            gate = review.get("gates", {}).get(key, {})
            eligible = ("PASS",) if key in HARD_GATES and key != "artifact_persistence" else ("PASS", "NOT_APPLICABLE")
            if (not isinstance(gate, dict) or gate.get("status") not in eligible
                    or not isinstance(gate.get("evidence"), str) or not gate["evidence"].strip()):
                return {"status": "BLOCKED", "reason": f"unverified gate: {key}"}
    return {"status": "VERIFIED", "revision": revision, "review_ids": ids}

def record_karma(plan, ledger, *, repo_root=ROOT):
    """Explicit local sink only. Never send raw prompts, configuration, or personal data."""
    from importlib.util import spec_from_file_location, module_from_spec
    root = Path(repo_root).resolve()
    destination = Path(ledger)
    if destination.is_symlink() or destination.resolve().is_relative_to(root):
        raise ValueError("ledger must be a private location outside the repository")
    module_path = root / "skills/karma/scripts/karma_ledger.py"
    spec = spec_from_file_location("canonical_karma_ledger", module_path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    # No prompt/arguments, raw assertions or user-provided evidence strings.
    safe_run_id = str(uuid.UUID(plan["run_id"]))
    status = plan["status"]
    if status not in ("BLOCKED", "NEEDS_INPUT", "PLANNED"):
        raise ValueError("invalid initialization status")
    return module.append(destination, {"run_id":safe_run_id, "protocol_version":VERSION,
        "test_id":"adaptive-initialization", "category":"other", "severity":"info",
        "status":"BLOCKED" if status == "BLOCKED" else "OBSERVED",
        "plan_status":status,"selected_count":len(plan["selected_functions"]),
        "interaction_required":plan["configuration"]["interactive"]})

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--inventory", action="store_true")
    parser.add_argument("--include-payload", action="store_true")
    parser.add_argument("--genius-mode", choices=("wrap", "refine"))
    parser.add_argument("--expansion-mode", choices=("expound", "exhaustive"))
    options = parser.parse_args()
    catalog = registry(options.root)
    if options.inventory:
        result = catalog
    else:
        result = initialize(sys.stdin.read(), catalog, genius_mode=options.genius_mode, expansion_mode=options.expansion_mode)
        if not options.include_payload:
            result.pop("payload")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result.get("status") == "BLOCKED" or result.get("unresolved_collisions") else 0

if __name__ == "__main__":
    sys.exit(main())
