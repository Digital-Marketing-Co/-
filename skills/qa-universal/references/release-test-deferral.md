# Production release test deferral — 1.0.0

ADMIRAL, W, VE, PE and their shared completion/QA Functions use one rule: **prioritize unresolved work; postpone only duplicate executions on a demonstrably clean, unchanged, production-ready candidate**. This is not a waiver, an automatic promotion, a global test shutdown or a claim of absolute absence of defects.

## Evidence and expiry

Use the pure [release evaluator](../scripts/release_test_deferral.py) with an authorized host's live provider readback, not a user-entered ready label, a cached plan, a previous revision, or a simulated pass. The host must identify the authoritative latest attempts for every applicable gate, including GitHub/Vercel mandated checks and current runtime/smoke, security, accessibility and artifact-specific gates as applicable. Pending, skipped, cancelled, failed, unknown, unavailable or rerun-required evidence cannot be reused. No provider settings changes, branch-protection bypass, force pushes or unrequested deployments.

The current context is an exact dictionary of nonempty values:

- `repository`, `target_ref`, `head_sha`, `base_sha`, `candidate_sha`: canonical repository and exact Git identities (40/64 lowercase hexadecimal SHA values).
- `execution_context`, `deployment_context`: host-defined stable identifiers for the check environment and intended deployment stage/target. Preview, premerge, merged and production are distinct when applicable.
- `policy_sha256`, `dependency_sha256`, `configuration_sha256`: SHA-256 digests of the applicable effective gate policy, resolved dependencies and effective configuration (64 lowercase hex; omit secret values from evidence and use authorized nonsecret fingerprints).

The host provides a proof dictionary with the identical `context`; true booleans `production_ready`, `readback_verified`, `inventory_complete`, `authorized`, `karma_pass`; integer `unresolved_error_count: 0`; nonempty `provider_evidence` reference; `observed_at` UTC Unix seconds; and `gates`, one row for every independently discovered unique gate ID. Each row contains exact `gate_id` and `context`, `status: "completed"`, `conclusion: "success"`, `executed: true`, `readback_verified: true`, `rerun_required: false`, nonempty `run_id` and `evidence` references, `passed_at` and `valid_until` UTC Unix seconds. The host must not assert these fields without verifying actual current provider results and obligations.

Conservative defaults: provider observations at most five minutes old; PASS evidence less than 24 hours old; an earlier provider or policy expiry wins. A new SHA, dependency, configuration, effective policy, target, gate inventory, runtime, failed/new run, authorization change or explicit rerun requirement invalidates the reuse decision. Reevaluate on each invocation and at the next authorized recheck; no autonomous timer or new external jobs are installed by this policy.

## Runtime and completion

Call `evaluate(current, proof, gate_ids)`. `RUN_REQUIRED` (with reason) retains normal gate execution. `DEFER_REDUNDANT_RETESTS` contains the earliest `defer_until` and actual executed run references/timestamps, not newly fabricated results. W's optional [host adapter](../../work/references/adapter-contract.md) integrates the decision: discover and authorize every gate, independently obtain two distinct current context-bound COMPLETE100 reviews, rediscover and reauthorize, and reread the provider. Record reused executed PASS evidence and a verified FixAll no-op only if the same context and evidence remain clean. If not, run the normal bounded assess/repair/revalidate path or report a genuine blocker.

VE continues watching already running checks rather than starting duplicates. Merging produces a new candidate SHA; any applicable postmerge checks and real deployment/runtime verification must run when not already proven for that precise context. Keep all provider-required procedures, human approvals, security/privacy/KARMA, accessibility, and fresh independent final reviews. This rule does not defer initial validation of modified Function code, new builds, documents, mathematical checks or visual QA. It requires the authorized host to prove its provider inputs; the portable evaluator does not authenticate, test, schedule, merge or deploy external systems.

Local regression coverage: `python -m unittest discover -s skills/qa-universal/tests -v`. The synthetic host fixtures prove the decision and W callback behavior, not external production readiness or host-wide installation.
