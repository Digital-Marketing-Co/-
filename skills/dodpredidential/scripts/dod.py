#!/usr/bin/env python3
"""Offline HOLOVERSE scene adapter; no rendering or networking."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import secrets

ROOT = Path(__file__).resolve().parents[2]
CONFIG = json.loads((ROOT / "dodpredidential/config.json").read_text(encoding="utf-8"))
EXPECTED = {
    "Function": "DODpredidential", "Aliases": ["DOD", "@DOD", "/DOD"],
    "HOLOVERSE": True, "GOD": True, "GENIUS": True, "PERFECT": True,
    "Unique": 1, "HyperRealistic": 1, "RealLifeHyperRealistic": 1,
    "tripSet": "perfectHILARIOUS", "FictionalWoodenEye": True,
    "ChildProtection": True, "EvidenceBased": True, "Gyroscope": True,
    "ReducedMotionSupport": True, "PaidCredits": 0,
    "OfficialGovernmentAffiliation": False,
}

def validate_config(config):
    if config.keys() != EXPECTED.keys() or any(
        type(config[k]) is not type(v) or config[k] != v for k, v in EXPECTED.items()
    ):
        raise ValueError("DOD configuration differs from approved values")

def resolve(command):
    if not isinstance(command, str) or not command:
        raise ValueError("Unknown DOD command")
    token = (command[1:] if command.startswith(("/", "@")) else command).lower()
    registry = json.loads((ROOT / "alias/aliases.json").read_text(encoding="utf-8"))
    if token == "dodpredidential":
        return token
    if token == "dod" and registry["aliases"].get(token) == "dodpredidential":
        return "dodpredidential"
    raise ValueError("Unknown DOD command")

def motion_mode(reduced_motion=False, activated=False, permission="unavailable"):
    if permission not in {"unavailable", "denied", "granted"}:
        raise ValueError("Invalid permission state")
    if reduced_motion or not activated:
        return "static"
    return "orientation" if permission == "granted" else "manual"

def design(rng):
    return {
        "subject": "original nonhuman floating wooden-eye sculpture with an amorphous bulbous body",
        "material": rng.choice(["polished burl", "wet ebony", "blond ash", "weathered teak"]),
        "surface": rng.choice(["iridescent lacquer", "dew droplets", "crystal filaments", "translucent resin"]),
        "lighting": rng.choice(["teal and gold caustics", "cyan and orchid rim light", "jade and amber reflections", "violet and turquoise volumetric light"]),
        "environment": rng.choice(["moonlit mangrove", "bioluminescent fern grotto", "crystalline tide pool", "misty orchid canopy"]),
        "comic_detail": rng.choice(["tiny floating teacup", "absurdly oversized monocle", "upside-down wooden umbrella", "orbiting rubber ducks"]),
        "silhouette": rng.choice(["pear-shaped", "teardrop", "asymmetric bean", "rounded spiral"]),
        "camera": rng.choice(["macro side view", "wide low angle", "three-quarter portrait", "eye-level closeup"]),
        "rendering": "cinematic photographic realism, physically based materials, optical depth, no human anatomy or insignia",
    }

def signature(visual):
    return hashlib.sha256(json.dumps(visual, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def reserve(ledger, digest):
    ledger = Path(ledger)
    ledger.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        with (ledger / digest).open("x", encoding="utf-8") as handle:
            handle.write(digest + "\n")
    except FileExistsError:
        return False
    return True

def build(command, ledger, seed=None, *, reduced_motion=False, activated=False, permission="unavailable"):
    resolve(command)
    validate_config(CONFIG)
    if seed is not None and type(seed) is not int:
        raise ValueError("Seed must be an integer")
    motion = motion_mode(reduced_motion, activated, permission)
    seed = secrets.randbits(64) if seed is None else seed
    rng = random.Random(f'{CONFIG["tripSet"]}:{seed}')
    for _ in range(256):
        visual = design(rng)
        digest = signature(visual)
        if reserve(ledger, digest):
            break
    else:
        raise RuntimeError("No unused design found within 256 attempts")
    return {
        "configuration": json.loads(json.dumps(CONFIG)),
        "seed": seed,
        "visualSignature": digest,
        "visual": visual,
        "holoverse": {
            "enabledByDefault": False, "layer": "foreground",
            "preserveExistingRealms": True, "decorative": True,
            "pointerEvents": "none",
            "altText": "Fictional floating wooden-eye sculpture with surreal lighting.",
            "motion": motion, "flash": False,
            "requestPermissionOnLoad": False, "manualControls": True,
            "staticContentParity": True,
        },
        "education": {
            "message": "Every child deserves safety, dignity and support.",
            "disclaimer": "Fictional artwork. No real person or government affiliation is depicted or implied.",
            "claims": [],
            "separateReadablePanel": True,
        },
        "reviewRequired": ["visual uniqueness", "non-identifiability", "no official imagery", "rendered accessibility", "photographic realism"],
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command")
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--reduced-motion", action="store_true")
    args = parser.parse_args()
    try:
        result = build(args.command, args.ledger, args.seed, reduced_motion=args.reduced_motion)
    except (ValueError, RuntimeError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
