"""Conservative H∞ command parser and structural graph closure audit (stdlib only)."""
import argparse
import json
import re
import sys

BRACED = re.compile(r"^\s*(?:[Hh](?:∞)?|[/@$]hierarchy|/h)\s*\{")
EXPLICIT = re.compile(r"^\s*(?:[/@$]hierarchy|/h|[Hh](?:∞)?)\s*$")
PREFIX = re.compile(r"^\s*(?:[/@$]hierarchy|/h|[Hh](?:∞)?)\s+(.+)$", re.S)


def parse(prompt):
    m = BRACED.match(prompt)
    if m:
        start = m.end()
        depth = 1
        escaped = False
        for pos in range(start, len(prompt)):
            ch = prompt[pos]
            if escaped:
                escaped = False
                continue
            if ch == "\\":
                escaped = True
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return dict(matched=True, subject=prompt[start:pos].strip(),
                                modifiers=prompt[pos+1:].strip(), repaired=False)
        return dict(matched=True, subject=prompt[start:].strip(),
                    modifiers="", repaired=True, unmatched_open_braces=depth)
    if EXPLICIT.match(prompt):
        return dict(matched=True, subject="", modifiers="", repaired=False)
    m = PREFIX.match(prompt)
    # H/h without braces is inherently ambiguous; ordinary mathematical
    # comparison/assignment forms and known units are not invocations.
    if m and not re.match(r"^(?:[=<>+*/-]|is\b|equals\b|kg\b|m\b|s\b|Hz\b)", m[1]):
        return dict(matched=True, subject=m[1].strip(), modifiers="", repaired=False)
    return dict(matched=False)


def nonempty(v):
    return isinstance(v, str) and bool(v.strip())


def audit(g):
    problems = []
    if not isinstance(g, dict):
        return {"valid": False, "errors": ["graph must be an object"], "complete": False}
    for field in ("scope", "root", "revision"):
        if not nonempty(g.get(field)):
            problems.append("missing " + field)
    root = g.get("root")
    revision = g.get("revision")
    raw_nodes = g.get("nodes")
    raw_sources = g.get("sources")
    raw_edges = g.get("edges", [])
    raw_reviews = g.get("reviews", [])
    for name, value in (("nodes", raw_nodes), ("sources", raw_sources),
                        ("edges", raw_edges), ("reviews", raw_reviews)):
        if not isinstance(value, list):
            problems.append(name + " must be a list")
    def objects(value):
        return [x for x in value if isinstance(x, dict)] if isinstance(value, list) else []
    for name, value in (("nodes", raw_nodes), ("sources", raw_sources), ("edges", raw_edges), ("reviews", raw_reviews)):
        if isinstance(value, list) and len(objects(value)) != len(value):
            problems.append(name + " contains a non-object")
    nodes, sources, edges, reviews = map(objects, (raw_nodes, raw_sources, raw_edges, raw_reviews))
    def index(items, kind):
        result = {}
        for item in items:
            key = item.get("id")
            if not nonempty(key):
                problems.append(kind + " missing id")
                continue
            if key in result:
                problems.append("duplicate " + kind + " id: " + key)
            result[key] = item
        return result
    ns, ss = index(nodes, "node"), index(sources, "source")
    for ident, source in ss.items():
        if not all(nonempty(source.get(k)) for k in ("title", "locator")):
            problems.append("incomplete source: " + ident)
    def check_refs(obj, label):
        refs = obj.get("sources")
        if not isinstance(refs, list) or any(not nonempty(x) or x not in ss for x in refs):
            problems.append("invalid source references: " + label)
            return []
        return refs
    if not nonempty(root) or root not in ns:
        problems.append("root not found")
    states = {k: 0 for k in ("pending", "visited", "closed", "blocked")}
    for ident, n in ns.items():
        if not nonempty(n.get("label")):
            problems.append("missing label: " + ident)
        status = n.get("status")
        if not isinstance(status, str) or status not in states:
            problems.append("invalid status: " + ident)
        else:
            states[status] += 1
        parent = n.get("parent")
        if ident == root:
            if parent is not None or "parent" not in n:
                problems.append("root parent must be null")
        elif not nonempty(parent) or parent not in ns:
            problems.append("unknown parent: " + ident)
        check_refs(n, ident)
        if status == "closed" and not nonempty(n.get("closure")):
            problems.append("closed node lacks closure evidence: " + ident)
        if status == "blocked" and not all(nonempty(n.get(k)) for k in ("blocker", "next_action")):
            problems.append("blocked node lacks blocker or next action: " + ident)
        # Trace primary-parent chain: detects cycles and disconnected roots.
        seen = set()
        cursor = ident
        while nonempty(cursor) and cursor in ns and cursor != root:
            if cursor in seen:
                problems.append("parent cycle involving " + ident)
                break
            seen.add(cursor)
            cursor = ns[cursor].get("parent")
        if cursor != root:
            problems.append("not rooted: " + ident)
    relation_keys = set()
    allowed = {"established", "causal", "association", "recommendation", "hypothesis", "evidence_gap", "conceptual"}
    for edge in edges:
        a, b, rel = (edge.get(k) for k in ("from", "to", "relation"))
        if not all(nonempty(x) for x in (a, b, rel)) or a not in ns or b not in ns:
            problems.append("edge with missing endpoint/relation")
            continue
        key = (a, b, rel)
        if key in relation_keys:
            problems.append("duplicate edge: " + repr(key))
        relation_keys.add(key)
        ev = edge.get("evidence")
        refs = check_refs(edge, repr(key))
        if not isinstance(ev, str) or ev not in allowed or not nonempty(edge.get("basis")):
            problems.append("edge lacks evidence class/basis: " + repr(key))
        elif ev in {"established", "causal", "association", "recommendation"} and not refs:
            problems.append("empirical or recommendation edge lacks sources: " + repr(key))
    for review in reviews:
        if not nonempty(review.get("revision")) or review.get("result") not in ("pass", "revise"):
            problems.append("invalid review")
    passes = 0
    for review in reversed(reviews):
        if review.get("revision") == revision and review.get("result") == "pass":
            passes += 1
        else:
            break
    complete = not problems and bool(ns) and states["closed"] == len(ns) and passes >= 2
    return {"valid": not problems, "complete": complete, "errors": problems,
            "nodes": len(ns), "states": states, "sources": len(ss),
            "successive_final_revision_passes": passes,
            "note": "Structural closure only; source validity and real-world exhaustiveness require separate review."}


def self_test():
    import copy
    cases = [
        ("H{Birth Control Pharmaceuticals}", "Birth Control Pharmaceuticals", ""),
        ("h{topic}", "topic", ""),
        ("H∞ {a {b} c} @genius", "a {b} c", "@genius"),
        ("H{States: for each X {H{lawyers}}}", "States: for each X {H{lawyers}}", ""),
        ("H{metals} descending by GBP/g", "metals", "descending by GBP/g"),
        ("/hierarchy renewable energy", "renewable energy", ""),
        ("@hierarchy spectroscopy", "spectroscopy", ""),
        ("$hierarchy genetics", "genetics", ""),
        ("/h astronomy", "astronomy", ""),
        ("H mathematics", "mathematics", ""),
        ("H", "", ""),
    ]
    for prompt, subject, suffix in cases:
        p = parse(prompt)
        assert p["matched"] and p["subject"] == subject and p["modifiers"] == suffix, p
    for prompt in ("Discuss hierarchy in nature", "The symbol H{topic} is an example", '"H{topic}"', "H = 3", "h is height"):
        assert not parse(prompt)["matched"], prompt
    assert parse("H{topic")["repaired"]
    g = {"scope": "Example finite taxonomy", "root": "r", "revision": "1",
         "nodes": [
             {"id": "r", "label": "Root", "parent": None, "status": "closed", "sources": [], "closure": "all fixture children accounted for"},
             {"id": "a", "label": "Child", "parent": "r", "status": "closed", "sources": ["s"], "closure": "fixture checked"}],
         "sources": [{"id": "s", "title": "Fixture source", "locator": "fixture:s"}],
         "edges": [{"from": "a", "to": "r", "relation": "part-of", "evidence": "conceptual", "sources": [], "basis": "fixture definition"}],
         "reviews": [{"revision": "1", "result": "pass"}, {"revision": "1", "result": "pass"}]}
    assert audit(g)["complete"]
    bad = copy.deepcopy(g); bad["nodes"][1]["parent"] = "a"; assert not audit(bad)["valid"]
    bad = copy.deepcopy(g); bad["nodes"][1]["sources"] = ["missing"]; assert not audit(bad)["valid"]
    bad = copy.deepcopy(g); bad["nodes"].append(bad["nodes"][1]); assert not audit(bad)["valid"]
    bad = copy.deepcopy(g); bad["nodes"][1].update(status="blocked", blocker="missing data", next_action="obtain data"); assert audit(bad)["valid"] and not audit(bad)["complete"]
    bad = copy.deepcopy(g); bad["edges"][0]["evidence"] = "causal"; assert not audit(bad)["valid"]
    bad = copy.deepcopy(g); bad["revision"] = "2"; assert not audit(bad)["complete"]
    bad = copy.deepcopy(g); bad["reviews"].append({"revision": "1", "result": "revise"}); assert not audit(bad)["complete"]
    bad = copy.deepcopy(g); bad["nodes"][1]["status"] = "pending"; assert not audit(bad)["complete"]
    bad = copy.deepcopy(g); bad["nodes"][1]["parent"] = []; assert not audit(bad)["valid"]
    assert not audit([])["valid"]
    print("28 parser and graph regression cases passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("parse"); p.add_argument("prompt")
    p = sub.add_parser("audit"); p.add_argument("file", help="JSON graph file")
    sub.add_parser("self-test")
    args = parser.parse_args()
    if args.command == "self-test":
        self_test()
    elif args.command == "parse":
        print(json.dumps(parse(args.prompt), ensure_ascii=False, indent=2))
    else:
        try:
            with open(args.file, encoding="utf-8") as f:
                result = audit(json.load(f))
        except (OSError, ValueError) as e:
            print(json.dumps({"valid": False, "complete": False, "errors": [str(e)]}))
            sys.exit(1)
        print(json.dumps(result, indent=2))
        if not result["valid"]:
            sys.exit(1)

if __name__ == "__main__":
    main()
