#!/usr/bin/env python3
"""Safe, deterministic slash-skill planning; never executes skill content."""
import argparse
import json
import re
import sys
from pathlib import Path
from function_inventory import inventory

TOKEN = re.compile(r"(?<![\w/@])[/@](?![/@])([A-Za-z][A-Za-z0-9_-]*|4629|6429)(?![\w/-]|\.\w)")
URL = re.compile(r"https?://\S+")
QUOTED = re.compile(r'(?:"[^"\n]*"|“[^”\n]*”|(?<![\w])\'[^\'\n]*\'(?![\w]))')
INLINE = re.compile(r"`[^`\n]*`")
FENCE = re.compile(r"```[\s\S]*?```")
ALIASES = {"banners": "banner", "chapter-banner": "banner", "image": "images", "wca": "wca-ivy-biblio", "ivy-biblio": "wca-ivy-biblio", "academy-ivy-biblio": "wca-ivy-biblio", "qa": "qa-universal", "perfect": "4629", "prfct": "4629", "prf": "4629", "prfc": "4629", "per": "4629", "6429": "4629"}
DEPENDENCIES = {"images": ["banner"], "atlas": ["banner"], "latex": ["itqe"], "qa-universal": []}
STAGES = ["atlas", "banner", "images", "itqe", "latex", "copyright", "compression", "qa-universal"]

def strip_inert(text):
    text = FENCE.sub(lambda m: " " * len(m.group()), text)
    text = INLINE.sub(lambda m: " " * len(m.group()), text)
    text = URL.sub(lambda m: " " * len(m.group()), text)
    text = QUOTED.sub(lambda m: " " * len(m.group()), text)
    return "\n".join(" " * len(line) if line.lstrip().startswith(">") else line for line in text.split("\n"))

def plan(text, available=None):
    found = [ALIASES.get(m.group(1).lower(), m.group(1).lower()) for m in TOKEN.finditer(strip_inert(text))]
    selected = list(dict.fromkeys(found))
    if available is not None:
        unknown = [x for x in selected if x not in available]
        selected = [x for x in selected if x in available]
    else:
        unknown = []
    edges = {}
    missing_dependencies = set()
    def add(name, stack=()):
        if name in stack:
            raise ValueError("cycle: " + " -> ".join((*stack, name)))
        if name in edges:
            return
        declared = DEPENDENCIES.get(name, [])
        missing_dependencies.update(x for x in declared if available is not None and x not in available)
        deps = [x for x in declared if available is None or x in available]
        for dep in deps:
            add(dep, (*stack, name))
        edges[name] = deps
    for name in selected:
        add(name)
    # Topological ordering with fixed tie-break, not prompt position.
    ordered = []
    pending = set(edges)
    while pending:
        ready = [x for x in pending if all(y in ordered for y in edges[x])]
        if not ready:
            raise ValueError("unresolved dependency cycle")
        ready.sort(key=lambda x: (STAGES.index(x) if x in STAGES else len(STAGES), x))
        chosen = ready[0]
        ordered.append(chosen)
        pending.remove(chosen)
    return {"requested": selected, "execution_order": ordered, "unknown": unknown,
            "dependencies": edges, "missing_dependencies": sorted(missing_dependencies), "blocked": bool(unknown or missing_dependencies), "banner_owner": "banner" if "banner" in edges else None,
            "supplementary_figures_owner": "images" if "images" in edges else None}

def available_skills(root):
    named, _ = inventory(root)
    return {ALIASES.get(name, name) for name in named}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt")
    ap.add_argument("--repo-root", type=Path)
    args = ap.parse_args()
    root = args.repo_root or Path(__file__).resolve().parents[3]
    # A real checkout routes through the shared inventory, not the compatibility
    # subset used by older Python callers and fixtures.
    if (root / "scripts/function_orchestration.py").is_file():
        sys.path.insert(0, str(root / "scripts"))
        import function_orchestration as orchestrator
        result = orchestrator.plan(orchestrator.inventory(root), args.prompt)
        result["unknown"] = [p["token"] for p in result["problems"] if p["status"] == "UNKNOWN"]
        result["missing_dependencies"] = [p["token"] for p in result["problems"] if p["status"] == "MISSING_DEPENDENCY"]
        result["banner_owner"] = "banner" if "banner" in result["dependencies"] else None
        result["supplementary_figures_owner"] = "images" if "images" in result["dependencies"] else None
    else:
        available = available_skills(args.repo_root) if args.repo_root else None
        result = plan(args.prompt, available)
    print(json.dumps(result, indent=2))
    return int(result["blocked"])

if __name__ == "__main__":
    raise SystemExit(main())
