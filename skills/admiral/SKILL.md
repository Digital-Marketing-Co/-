---
name: admiral
description: Coordinate authorized task nodes, recover missing resources after 404 responses, and delegate independent completion checks.
metadata:
  version: "1.7.0"
  aliases: [ADMIRAL, /ADMIRAL, "@ADMIRAL"]
---
# ADMIRAL — Recursive execution and resource recovery

Use the shared adaptive initializer and quality contract once per run. Preserve the verbatim payload, revision, run ID, authorization, KARMA review, and verified evidence. Use the [DON parent data model](../don/SKILL.md) and [A/ActiveTask controller](../a/SKILL.md) for multi-task coordination. DON and A are portable repository components, not independent external host capabilities.

- Inventory all applicable task nodes, prerequisites, repository implementations, runtime environments, and completion gates. Use canonical Function IDs, exact paths, and the current revision. Deduplicate shared work; allow independent authorized work in parallel where safe. Detect cycles and bound work, retries, and elapsed time.
- For every 404, distinguish an incorrect alias, case, path, revision, absent resource, permission boundary, and unknown cause. Search the canonical catalog, exact-case paths, aliases, history and authorized alternatives; do not guess files, infer absence from a 404, or retry unchanged failures without new evidence.
- For Function definitions use the [recovery adapter](scripts/recover_404.py) and the existing canonical resolver. It checks access and KARMA before retrieval, verifies revision, exact path, byte digest and known companion resources, and requires host dependency evidence. Repeated reads share a revision-bound cache. Unknown or inaccessible definitions remain blocked pending authorized history review.
- For confirmed defects, delegate targeted repair and revalidation to the existing W and FixAll handlers. Do not create duplicate completion, error repair, or release engines. COMPLETE100 routes to Complete and independently certifies the final revision with the existing shared verifier. New definitions require verified absence in the applicable catalog, user authorization, regression coverage, and normal repository review.
- Reduce latency by using measured dependency order, cached valid results, incremental checks, bounded batching, and useful partial outputs. Never skip KARMA, authorization, privacy, security, accessibility, or other required checks. SENTINEL is a proposed prediction stage; reuse KARMA's existing evidence ledger and deterministic checks until an approved, tested model exists. Do not claim host-wide installation, neural training, continuous monitoring, or a release without evidence.
- On production-ready, error-free builds, invoke the [shared release test-deferral contract](../qa-universal/references/release-test-deferral.md) through W: postpone only duplicate test executions backed by current, exact-candidate, actually executed passing evidence for the complete gate inventory. Prioritize unfinished or failing builds; keep independent final reviews, live readback, authorization and every mandatory check. Any drift, expiration, new runtime, missing evidence or provider-required rerun restores normal execution. Never defer validation of this policy change itself.
- Use the [shared learning growth contract](../qa-universal/references/learning-growth-contract.md) for each applicable task cohort: identify missing independent observations, prevent duplicates and label conflicts, and validate host capability evidence. Read the task-local initializer report rather than creating a second learner, collector, or dispatcher. Explicit training approval and passing KARMA checks remain mandatory.
- Keep immutable repository references: functions = https://GitHub.com/Digital-Marketing-Co/-; REPO1 = https://GitHub.com/Digital-Marketing-Co/1; production domain = https://WebDevelopment.tv; Vercel project = webdevelopment-tv; branch = main. Resolve identifiers case-insensitively, not URLs, paths, or payloads.
- For authorized external releases, use the existing PE-to-VE handoff, exact candidate SHA, applicable required checks, normal merge rules, and independent runtime verification. A repository change is not a website release.

See [adapter contract](references/adapter-contract.md). This portable adapter cannot provision or modify external resources; the authorized host owns actual operations and deadlines.
