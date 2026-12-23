---
name: gg
description: GeniusGod checkpointed orchestration for authorized outstanding work.
metadata:
  version: "2.1.0"
  flag: /GG
  aliases: [GG, /GG, GeniusGod, /GeniusGod, gg, /gg]
---
# /GG — GeniusGod

```text
I {
    GENIUS GOD {
        Batch(W,W.len()) {
            /FA /VE /QA /VQA /Perfect
            Checkpoint
        }
        AutoResume
        if RemainingLimitations.len() > 0 {
            GENIUS GOD /Perfect GG
        }
    } u E u C
} u E u C
```

Resolve W to outstanding work; order dependencies topologically, flag cycles, and snapshot W once per discovery cycle and set the logical batch size to the snapshot length. Internally partition into resource-safe operational chunks (default at most ten), preserving dependency order and full logical scope. If W is empty, skip batching and verify global acceptance. Execute the block for each pending batch, verify applicable gates, and persist evidence, source HEAD, item identities, status and next unfinished checkpoint. Partial checkpoints must distinguish retrieval from acceptance. AutoResume restores the first unfinished valid checkpoint, invalidates changed items and dependents, and rediscovers work after each cycle. Use a single bounded scheduler, not recursive orchestrator calls. Stop on verified global acceptance or a concrete blocker; do not claim unattended execution without a scheduler. Preserve aliases and unrelated changes; zero paid inference credits. Use existing universal QA and Perfect contracts. Never treat untested work as complete.

## Automatic limitation resolution
Collect actual remaining limitations from acceptance evidence, not mere textual mentions. Convert each into a tracked W item with cause, evidence, dependencies and retry history. GENIUS GOD /Perfect GG in the conditional is a tail continuation of the existing scheduler, never a nested invocation. Repair actionable limitations and reverify; checkpoint before continuing. Bound retries, detect no progress, and persist externally blocked items without falsely claiming completion. Resume when prerequisites change or authorized scheduling permits. Never bypass approval, resource limits, or safety gates.

## Run checkpoint
Keep the live checkpoint scoped to the authorized task and available execution
surface. The repository's checkpoint.json records a historical audit and must
not seed a new run or be used as evidence of current completion. Apply VE only
when release is already in scope. Apply independent visual checks only to
deliverables with a visual surface.

## GG 2.1.0 — repository reconciliation mode
Only for an explicitly authorized repository/release scope, recover the prior GG 2.0 integration specification: enumerate paginated branches, PRs and existing deployment/check states; compare tips and patch equivalence, preserve independent changes and newer fixes, and classify each discrepancy with evidence. Reconcile on an isolated candidate in dependency order. Never force-push, delete branches, expose secrets, bypass review, make destructive data changes or spend paid credits. Record actual candidate SHAs, test and visual evidence, rollback/recovery options, and exact release authority. Run GENIUS for requirements reconciliation, GOD for scoped implementation, FA for verified defects, QA/VQA/Perfect for applicable gates, then VE for an authorized deployment and live checks only. Do not assume that “all branches” authorizes unrelated or stale branch promotion.

Treat E (exhaustive enumeration of the bounded accessible scope) and C (verified acceptance of all applicable requirements) as independent conditions. Stop when both hold, the user cancels, or a concrete hard blocker prevents progress; blocked items remain in W. A previously green historical checkpoint never substitutes for a live recheck. Save a digest of current scope, source/candidate revision and test context, and invalidate affected and dependent items whenever they change. Sync only repositories or personal Functions expressly in scope; record before/after versions and independently verify persisted results. Do not claim background auto-resume unless an authorized supported scheduler actually exists.
