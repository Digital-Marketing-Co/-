# Quality checks

- DOD, @DOD and /DOD resolve case-insensitively to dodpredidential. Reject unknown commands and alias collisions.
- Configuration matches the approved values, including integer 1 for Unique and both realism flags, integer 0 for PaidCredits and false for OfficialGovernmentAffiliation.
- Unique=1 reserves each visual design digest once per ledger, including concurrent runs. Visual fields, not seed or run timestamp, determine the digest. Exhaustion stops with an error; do not reuse an existing design. A fresh ledger has no cross-ledger history. Review rendered image similarity separately.
- Scene inputs are integer seeds and motion preferences only; no arbitrary claims, people, image references, or government identifiers are accepted. Render an abstract nonhuman wooden-eye object with physically based materials and surreal photorealistic lighting; no real-person likeness or official symbols. Independent image review remains mandatory.
- HOLOVERSE extension follows the existing eight-layer composition, uses the foreground only, preserves all six scenes and declares decorative semantics and text alternatives. Motion starts off; no flashing, permission request or orientation stream on load. Reduced motion overrides all other inputs. Permission denial, unavailable sensors and manual interaction retain content parity.
- In the eventual UI, verify labels, focus, keyboard, touch, screen-reader behavior, contrast, 320px reflow, horizontal orientation and static display. An automated scene-contract test is not rendered accessibility certification.
- No paid credits, external services, tracking or network calls in this adapter. Zero-cost renderer availability must be verified separately.
- Keep a separate, source-reviewed education panel. The fictional apparition is entertainment, not proof, a treatment or a proven intervention. Do not solicit or store victim details.

Run the local tests from the repository root:

```bash
python3 -m unittest discover -s skills/dodpredidential/scripts -p 'test_*.py' -v
python3 scripts/validate_skills.py
```

Record the exact revision and results; distinguish contract testing, visual review, host alias activation, and live site integration. Do not mark the latter three passed without observing them.
