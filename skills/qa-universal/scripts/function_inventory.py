"""Read-only discovery for personal Function checkouts and named project layouts."""
from collections import defaultdict
from pathlib import Path
import re

NAME = re.compile(r"(?m)^name:\s*(?:'([^'\n]+)'|\"([^\"\n]+)\"|([A-Za-z0-9-]+|🎨))\s*$")


def manifest_name(path):
    text = path.read_text(encoding="utf-8")
    parts = text.split("---", 2)
    if len(parts) != 3 or parts[0].strip():
        raise ValueError("missing YAML frontmatter")
    match = NAME.search(parts[1])
    if not match:
        raise ValueError("missing/invalid name")
    return next(value for value in match.groups() if value is not None)


def discover(root):
    root = Path(root).resolve()
    paths = set(root.glob("*/SKILL.md")) | set((root / "skills").glob("*/SKILL.md"))
    return sorted(p for p in paths if p.is_file() and p.parent.name not in {"uninstalled", ".git"} and not p.parent.name.startswith("."))


def inventory(root):
    entries = defaultdict(list)
    invalid = []
    for path in discover(root):
        try:
            entries[manifest_name(path)].append(path)
        except (OSError, UnicodeError, ValueError) as exc:
            invalid.append({"path": str(path), "error": str(exc)})
    return dict(entries), invalid
