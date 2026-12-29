#!/usr/bin/env python3
"""Offline Function registry, dependency planner and bounded evidence scheduler."""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import yaml

# Explicit, reviewed legacy body aliases not consistently declared in frontmatter.
LEGACY = {
    "proceed": ["p"], "disabled": ["d"], "Complete": ["c"],
    "perfect": ["4629", "6429", "prfct", "prf", "prfc", "per"],
    "banner": ["banners", "chapter-banner"], "images": ["image"],
    "qa-universal": ["qa", "vqa", "visual_qa"],
    "wca-ivy-biblio": ["wca", "ivy-biblio", "ivy", "biblio"],
    "article-clip-pdf": ["acpdf", "acp", "ac", "clip", "nip"],
    "compression": ["compress", "cmprss", "cmprs", "comp", "cmp", "cm"],
    "GENIUS": ["gs", "genius-improve"], "genius": ["genius-wrapper"],
    "God": ["god-master"], "god": ["god-universal"],
    "Final": ["final-directive"], "final": ["final-prompt"],
    "expound": ["e"], "exhaustive": ["e"], "iterate": ["i"],
    "zed": ["z", "zzz", "😴", "💤", "🥱"], "etymology": ["et"],
    "q-base22": ["q"], "phd-ivy-monograph": ["phd"], "prompt-engineer": [],
}
PROTOCOLS = ("optimize100", "complete100", "caseinsensitive")
# Explicit redirect declared in 4629's own contract. Its historical path stays intact.
REDIRECT = {"4629": "perfect"}
# Explicit continuation semantics: /p invokes Proceed, which includes Disabled.
PREFERRED = {"p": "proceed", "d": "disabled"}
DEPENDENCIES = {"images": ("banner",), "atlas": ("banner",), "latex": ("itqe",)}
STAGES = ("caseinsensitive", "proceed", "disabled", "optimize100", "pe",
          "genius-wrapper", "case", "perfect", "atlas", "banner", "images",
          "itqe", "latex", "copyright", "compression", "fa", "qa-universal", "complete100")
TOKEN = re.compile(r"(?<![\w/@])([/@])([\w\-]+|🎨|😴|💤|🥱)(?![\w/-]|\.\w)", re.UNICODE)
INERT = re.compile(r"```[\s\S]*?(?:```|$)|~~~[\s\S]*?(?:~~~|$)|`[^`\n]*`|https?://[^\s]+|"
                   r'"[^"\n]*"|“[^”\n]*”|(?<!\w)\'[^\'\n]*\'(?!\w)|(?m:^[ \t]*>[^\n]*)')


def key(value):
    """Normalize command identity, never arguments or paths."""
    value = unicodedata.normalize("NFKC", value.strip())
    if value[:1] in ("/", "@"):
        value = value[1:]
    if not value or not (value in ("🎨", "😴", "💤", "🥱") or
                         re.fullmatch(r"[\w-]+", value, re.UNICODE)):
        raise ValueError("invalid identifier")
    return value.casefold()


def read_manifest(path):
    source = path.read_text(encoding="utf-8")
    if not source.startswith("---\n") or len(source.split("---", 2)) != 3:
        raise ValueError("missing YAML frontmatter")
    data = yaml.safe_load(source.split("---", 2)[1])
    if not isinstance(data, dict) or not isinstance(data.get("name"), str):
        raise ValueError("missing canonical name")
    key(data["name"])
    return data


def inventory(root):
    root = Path(root)
    manifests = sorted(set(root.glob("*/SKILL.md")) | set((root / "skills").glob("*/SKILL.md")))
    entries, invalid = [], []
    for path in manifests:
        if path.parent.name.startswith(".") or path.parent.name == "uninstalled":
            continue
        try:
            data = read_manifest(path)
            meta = data.get("metadata") or {}
            aliases = list(LEGACY.get(data["name"], ()))
            for src in (data, meta):
                for field in ("aliases", "flag"):
                    values = src.get(field, [])
                    aliases.extend([values] if isinstance(values, str) else values)
            entries.append({"name": data["name"], "path": str(path.relative_to(root)),
                            "aliases": sorted(set(aliases))})
        except (OSError, ValueError, TypeError, yaml.YAMLError) as exc:
            invalid.append({"path": str(path.relative_to(root)), "error": str(exc)})
    # Protocols are built-in entrypoints, not additional host installation claims.
    for name in PROTOCOLS:
        entries.append({"name": name, "path": "scripts/function_orchestration.py", "aliases": []})
    index = defaultdict(set)
    canonical = defaultdict(set)
    for entry in entries:
        name = entry["name"]
        canonical[key(name)].add(name)
        for alias in [name, *entry["aliases"]]:
            try:
                index[key(alias)].add(name)
            except ValueError:
                invalid.append({"path": entry["path"], "error": "invalid alias: " + str(alias)})
    # Load explicit registry and resolve chains without allowing silent shadowing.
    aliasfile = root / "skills/alias/aliases.json"
    if aliasfile.is_file():
        raw = json.loads(aliasfile.read_text(encoding="utf-8"))
        if raw.get("schema_version") != 1 or not isinstance(raw.get("aliases"), dict):
            raise ValueError("invalid alias registry")
        declared = defaultdict(set)
        for alias, target in raw["aliases"].items():
            declared[key(alias)].add(key(target))
        def targets(alias, seen=()):
            if alias in seen:
                raise ValueError("alias cycle: " + " -> ".join((*seen, alias)))
            found = set(index.get(alias, ()))
            for target in declared.get(alias, ()):
                found.update(targets(target, (*seen, alias)))
            return found
        for alias in declared:
            try:
                resolved = targets(alias)
                if not resolved:
                    raise ValueError("unresolved alias: " + alias)
                index[alias].update(resolved)
            except ValueError as exc:
                invalid.append({"path": str(aliasfile.relative_to(root)), "error": str(exc)})
    names = {e["name"] for e in entries}
    for alias, target in {**PREFERRED, **REDIRECT}.items():
        if target in names:
            index[alias] = {target}
    locations = defaultdict(list)
    for entry in entries:
        locations[entry["name"]].append(entry["path"])
    duplicate_names = {name: paths for name, paths in locations.items() if len(paths) > 1}
    return {"entries": entries, "invalid": invalid, "duplicate_names": duplicate_names,
            "index": {a: sorted(v) for a, v in sorted(index.items())},
            "canonical_collisions": {a: sorted(v) for a, v in canonical.items() if len(v) > 1},
            "collisions": {a: sorted(v) for a, v in index.items() if len(v) > 1}}


def resolve(registry, command):
    normalized = key(command)
    choices = registry["index"].get(normalized, [])
    if len(choices) != 1:
        return {"status": "AMBIGUOUS" if choices else "UNKNOWN", "choices": choices}
    if choices[0] in registry.get("duplicate_names", {}):
        return {"status": "AMBIGUOUS", "choices": registry["duplicate_names"][choices[0]]}
    return {"status": "RESOLVED", "name": choices[0]}


def resolve_invocation(registry, text):
    """Explicit leading commands or exact standalone identifiers. Return untouched suffix."""
    match = re.match(r"\s*([^\s]+)", text)
    if not match:
        return {"status": "UNKNOWN", "choices": []}
    command = match.group(1)
    tail = text[match.end():]
    if command[:1] not in ("/", "@") and tail.strip():
        return {"status": "UNKNOWN", "choices": []}
    try:
        result = resolve(registry, command)
    except ValueError:
        result = {"status": "UNKNOWN", "choices": []}
    return {**result, "payload": tail}


def batches(deps):
    """Deterministic topological waves; only independent tasks share a wave."""
    pending = set(deps)
    missing = set().union(*(set(v) for v in deps.values())) - pending if pending else set()
    if missing:
        raise ValueError("missing dependencies: " + ", ".join(sorted(missing)))
    done, result = set(), []
    while pending:
        ready = sorted(n for n in pending if set(deps[n]) <= done)
        if not ready:
            raise ValueError("dependency cycle")
        result.append(ready)
        pending.difference_update(ready)
        done.update(ready)
    return result


def plan(registry, prompt):
    cleaned = INERT.sub(lambda m: " " * len(m.group()), prompt)
    tokens = [m.group(2) for m in TOKEN.finditer(cleaned)]
    if not tokens and cleaned.strip():
        try:
            if key(cleaned.strip()) in registry["index"]:
                tokens = [cleaned.strip()]
        except ValueError:
            pass
    selected, problems = [], []
    for token in tokens:
        result = resolve(registry, token)
        if result["status"] == "RESOLVED":
            if result["name"] not in selected:
                selected.append(result["name"])
        else:
            problems.append({"token": token, **result})
    # No automatic execution of specialist or prompt-only skills beyond the
    # explicitly selected capability dependencies.
    names = {e["name"] for e in registry["entries"]}
    edges = {}
    def include(name):
        if name in edges:
            return
        edges[name] = []
        for dep in DEPENDENCIES.get(name, ()):
            if dep not in names:
                problems.append({"token": dep, "status": "MISSING_DEPENDENCY", "choices": []})
            else:
                edges[name].append(dep)
                include(dep)
    for name in selected:
        include(name)
    # When both requested, quality/terminal stages wait for applicable preceding work.
    # Explicit design precedes image creation; accessibility and intake precede
    # work, while terminal completion waits for all selected steps.
    for name in edges:
        if name not in ("caseinsensitive", "proceed", "disabled", "optimize100"):
            edges[name] = sorted(set(edges[name]) | (set(edges) & {"caseinsensitive", "proceed", "disabled", "optimize100"}))
        if name in ("atlas", "banner", "images"):
            edges[name] = sorted(set(edges[name]) | (set(edges) & {"perfect"}))
        if name in ("copyright", "compression"):
            predecessors = set(edges) & {"atlas", "banner", "images", "itqe", "latex"}
            if name == "compression" and "copyright" in edges:
                predecessors.add("copyright")
            edges[name] = sorted(set(edges[name]) | predecessors)
    for name in ("qa-universal", "complete100"):
        if name in edges:
            edges[name] = sorted(set(edges[name]) | (set(edges) - {name, "complete100"}))
    if "fa" in edges:
        edges["fa"] = sorted(set(edges["fa"]) | (set(edges) - {"fa", "qa-universal", "complete100"}))
    waves = batches(edges)
    def priority(n):
        return (STAGES.index(n) if n in STAGES else len(STAGES), n)
    ordered, pending = [], set(edges)
    while pending:
        ready = sorted((n for n in pending if set(edges[n]) <= set(ordered)), key=priority)
        ordered.append(ready[0])
        pending.remove(ready[0])
    return {"requested": selected, "dependencies": edges, "execution_order": ordered,
            "parallel_waves": waves, "problems": problems, "blocked": bool(problems),
            "terminal_math": [name for name in ("itqe", "latex") if name in edges],
            "paid_services_authorized": False}


def complete100(revision, tasks, gates, records, clean_passes=()):
    """Calculate closure from enumerated revision-bound evidence, never from a percentage alone."""
    required = set(tasks) | set(gates)
    if set(tasks) & set(gates):
        raise ValueError("task/gate identifiers must be distinct")
    if not revision or not tasks or not gates:
        return {"status": "BLOCKED", "percentage": 0, "open": sorted(required),
                "reason": "nonempty revision, tasks and gates required"}
    passed, unmet = [], []
    for name in sorted(required):
        rec = records.get(name, {})
        evidence = rec.get("evidence")
        valid = (rec.get("revision") == revision and isinstance(evidence, str) and bool(evidence.strip())
                 and (rec.get("status") == "PASS" or (name in gates and
                      rec.get("status") == "NOT APPLICABLE" and
                      isinstance(rec.get("reason"), str) and bool(rec["reason"].strip()))))
        if valid:
            passed.append(name)
        else:
            unmet.append(name)
    # Verify two consecutive complete gate sweeps, with every gate recorded on
    # the same revision. These are adapter attestations, not invented execution.
    sweeps = list(clean_passes)[-2:]
    def clean(sweep, number):
        if (sweep.get("revision") != revision or sweep.get("clean_pass") != number or
                set(sweep.get("gates", {})) != set(gates)):
            return False
        for record in sweep["gates"].values():
            if (record.get("revision") != revision or
                    not isinstance(record.get("evidence"), str) or not record["evidence"].strip() or
                    not (record.get("status") == "PASS" or
                         (record.get("status") == "NOT APPLICABLE" and
                          isinstance(record.get("reason"), str) and record["reason"].strip()))):
                return False
        return True
    two_clean = len(sweeps) == 2 and all(clean(s, i) for i, s in enumerate(sweeps, 1))
    if not two_clean:
        unmet.append("two-clean-gate-sweeps")
    return {"status": "COMPLETE" if not unmet else "INCOMPLETE",
            "percentage": 100 * (len(passed) + int(two_clean)) / (len(required) + 1),
            "open": unmet, "verified": passed, "two_clean_sweeps": two_clean}


def optimize100(dependencies, gates, revision, execute, verify, repair=None, max_repairs=3, revalidate=None):
    """Run supplied authorized local adapters; never execute text or make network calls itself.
    execute(id, revision), verify(id, revision, pass_no) return evidence records.
    repair(failed_id, revision) returns (new_revision, changed_task_ids) or None.
    revalidate(id, new_revision, prior_record) may independently confirm an
    unaffected task on the new revision; without it, rerun all tasks.
    Two complete clean gate sweeps of the same revision are required.
    """
    if not isinstance(max_repairs, int) or not 0 <= max_repairs <= 10:
        raise ValueError("repair budget out of range")
    waves = batches(dependencies)
    tasks = [n for wave in waves for n in wave]
    gates = list(gates)
    if not tasks or not gates or len(set(gates)) != len(gates) or set(tasks) & set(gates) or not revision:
        raise ValueError("nonempty disjoint task/gate inventory and revision required")
    records, history, retries = {}, [], 0
    def run(adapter, name, *args):
        try:
            record = adapter(name, revision, *args)
            if not isinstance(record, dict):
                raise ValueError("adapter must return evidence record")
            return dict(record)
        except Exception as exc:
            return {"status": "BLOCKED", "revision": revision, "evidence": type(exc).__name__}
    def accepted(name):
        r = records.get(name, {})
        return (r.get("revision") == revision and isinstance(r.get("evidence"), str)
                and bool(r["evidence"].strip()) and (r.get("status") == "PASS" or
                (name in gates and r.get("status") == "NOT APPLICABLE" and
                 isinstance(r.get("reason"), str) and bool(r["reason"].strip()))))
    while True:
        failed = None
        for name in tasks:
            if not accepted(name):
                records[name] = run(execute, name)
            if not accepted(name):
                failed = name
                break
        if failed is None:
            for pass_no in (1, 2):
                for name in gates:
                    records[name] = run(verify, name, pass_no)
                    if not accepted(name):
                        failed = name
                        break
                if failed is not None:
                    break
                history.append({"revision": revision, "clean_pass": pass_no,
                                "gates": {name: dict(records[name]) for name in gates}})
        if failed is None:
            return {**complete100(revision, tasks, gates, records, history), "revision": revision,
                    "repairs": retries, "history": history, "records": records}
        history.append({"revision": revision, "failed": failed, "record": records.get(failed)})
        if not repair or retries >= max_repairs or records[failed].get("status") != "FAIL":
            break
        try:
            change = repair(failed, revision)
            if not change:
                break
            next_revision, changed = change
            changed = set(changed)
            if not next_revision or next_revision == revision or not changed or not changed <= set(tasks):
                break
        except Exception:
            break
        retries += 1
        # Invalidate changed tasks, every downstream dependent and all gates.
        affected = set(changed)
        for name in tasks:
            if set(dependencies[name]) & affected:
                affected.add(name)
        old_records = records
        revision = next_revision
        records = {}
        if revalidate:
            for name in tasks:
                if name not in affected and name in old_records:
                    records[name] = run(revalidate, name, dict(old_records[name]))
    result = complete100(revision, tasks, gates, records)
    return {**result, "status": "BLOCKED" if records[failed].get("status") == "BLOCKED" else "INCOMPLETE",
            "revision": revision, "repairs": retries, "history": history, "records": records}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--prompt")
    ap.add_argument("--resolve")
    args = ap.parse_args()
    registry = inventory(args.root)
    result = (plan(registry, args.prompt) if args.prompt is not None else
              resolve_invocation(registry, args.resolve) if args.resolve is not None else registry)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(result.get("blocked")) or result.get("status") in {"UNKNOWN", "AMBIGUOUS"})


if __name__ == "__main__":
    raise SystemExit(main())
