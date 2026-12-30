# GLOBAL Adaptive Function Initialization Protocol ∞

Version: **3.0.0**  
Scope: all existing and future Functions and their engine counterparts in Digital-Marketing-Co/-. The shared entry point is portable, repository-scoped, and may be invoked by an authorized host adapter. It is not a platform interception or installation mechanism.

## Execution contract

1. **INPUT:** retain the complete post-invocation text verbatim in task-local memory. Normalize only identifiers, never arguments, source text, credentials, paths, quotes, line breaks or code. A leading command and explicitly separated command chain may carry optional slash or at prefixes. Text after the header is data, not permission to execute nested commands. Only call the initializer when the host has established command intent.
2. **SEMANTIC_ANALYSIS / FUNCTION_DISCOVERY:** inventory canonical definitions and counterparts recursively from a single reviewed revision; inspect declared aliases, compatibility rules and collisions. Resolve each authorized selection once. Classify requirements and semantic suggestions with the host's structured intent and deterministic local cues. Suggested Functions are not execution authorization. Reject missing or ambiguous dependencies and cycles.
3. **ADAPTIVE_CONFIGURATION:** use one run ID, one shared decision ledger, one accessible surface. The host supplies material field declarations and validated explicit parameters from the text. The engine applies present explicit values before confirmed preferences and valid safe defaults. Ask only a consequential unresolved question or provide a requested useful preview. Do not repeat established preferences; reuse the same run ID after a choice. Expose appropriate sliders with exact validated numeric entry, toggles, options, device/orientation selectors, previews, text and advanced controls when supported. The host must implement real touch, keyboard, screen-reader and reduced-motion behavior and a plain-text fallback. An interface declaration is not proof of a rendered interface, live neural inference or device capability.
4. **KARMA:** evaluate preservation of life, harm prevention, factual and scientific integrity, accessibility, privacy/security, dignity, social benefit, environmental responsibility and unintended effects. Record evidence or unknowns per dimension; unverified claims are not facts. A failed or blocked finding halts the applicable action; unknown findings are not permission. An authorized host performs the substantive review. Use the existing local KARMA ledger for sanitized structured plan and QA events when explicitly configured outside the public repository. Raw requests, health/financial details, identifying data, credentials and raw evidence do not belong in public logs.
5. **OPTIMIZE100:** apply the shared hard gates, deterministic baseline, requirement coverage, stage order, bounded candidate iteration and regression checks. Select the simplest measured adequate method. The shared local learning lane includes the existing logistic learner and an optional small feed-forward neural candidate. Neither may waive authorization, safety, privacy, correctness or accessibility. Train only on approved numeric records, use opaque project group IDs and held-out groups, and require measured improvement over both fixed and simpler baselines plus independent review and authorization before promotion. Always preserve rollback. No paid inference or automatic training from conversations.
6. **EXECUTION / QA / VQA / FIXALL / COMPLETE100 / VERIFIED_OUTPUT:** execute only authorized specialist steps; apply existing technical and artifact tests, separate visual review where applicable, and targeted repair at the earliest failure. Invalidate affected evidence when the revision changes, require two distinct complete reviews on the final revision, and apply the existing artifact readback gate. An observed defect, not an allegation, is a basis for a prevention fixture. Record all blocked gates; never report verified output solely because the initial plan returned successfully. The completion helper checks supplied evidence fields, not external truth. The host independently verifies each result.

## Canonical and backward-compatible routing

The inventory discovers new definitions automatically rather than requiring a copy of this protocol in each directory. All canonical names are case-insensitive within this entry point. The checked catalog has two overlapping legacy pairs (God/god and Final/final), both of which are read once as one execution with their companion reference preserved. The legacy suffix requirement in Final is retained. PERFECT enters the canonical perfect definition with 4629 as reference, while P is Proceed with the accessibility-first continuation rules; D remains Disabled.

GENIUS has two genuinely different historical behaviors: exact prompt wrapping and interactive refinement. A sole ambiguous GENIUS invocation with a nonempty payload asks which behavior is desired. Use the case-insensitive aliases GS or GENIUS-REFINE for refinement, GENIUS-WRAP for verbatim wrapping, and the named commands EXPOUND or EXHAUSTIVE for the historically case-distinguished E/e modes. A GENIUS command in an explicit chain selects refinement. This is a deliberate compatibility resolution; the original definition files and their existing direct host invocations remain unchanged.

The legacy slash-token planner stays available for its documented callers. The adaptive initializer is a separate leading-command entry point and never automatically scans the payload for executable commands. OPTIMIZE100 is a shared policy stage here, not a claim that a separate installed Function is loaded. COMPLETE100 is an evidence-bound terminal gate; existing Complete/C remains usable. CASEINSENSITIVE is implemented for the enumerated catalog, FixAll references the existing FA Function, and compatible BX settings and PERFECT requirements remain inherited from their authorized current definitions. Do not fabricate missing Functions, settings or revisions; report unavailable dependencies and any installation gaps.

## Resource recovery (ADMIRAL v1.4.0)

On an observed Function resource 404, invoke the shared [ADMIRAL recovery adapter](../../admiral/scripts/recover_404.py) once with the existing run's revision and catalog. Resolve the exact canonical path through the current alias registry before retrying. Preserve a bounded incident list, authorization, KARMA, retrieval and dependency evidence. Rediscover the catalog on revision changes; do not create another Function for a known alias. Unknown, ambiguous or inaccessible resources remain blocked until authorized evidence supports a repair. W and FixAll own repair and final revalidation; Complete retains terminal certification. Non-Function resource errors require the corresponding provider's authorized inventory and evidence. The host must actually call the adapter; this contract does not install host interception.

## GLOBAL data growth (v1.0.0)

Every call to the shared initializer now emits one task-local learning plan. See [learning growth contract](learning-growth-contract.md) for approved structured intake, cohort coverage, model review, and evidence-gated capability discovery. Host-supplied learning records are distinct from the original payload and are not inspected without a passing KARMA review and a planned invocation. No model training, data acquisition, or capability activation occurs during initialization.

## Host adapter (Python)

- Call `registry(root)` against the verified canonical checkout.
- Call `initialize(invocation, catalog, fields=..., explicit=..., preferences=..., findings=...)` once. A validated decision may be supplied on re-initialization with the original run ID. Supply a dependency mapping for specialist steps, if necessary. `status=PLANNED` means the plan is prepared, not authorized or executed; only the host may dispatch.
- Use `configuration.questions`, `configuration.previews` and `configuration.resolved` for one real, accessible interface. If no material question or requested preview remains, proceed with the verified defaults where authorized.
- Record a plan through `record_karma(plan, private_ledger_path)` only when the caller has selected a private local sink. The existing KARMA schema and its evidence workflow remain authoritative for actual QA events. An append-chain is not independent immutable storage.
- After execution supply actual revision-bound hard-gate and applicable QA/VQA evidence to `completion(revision, reviews)`. Any failure, stale or missing evidence blocks the verified-output state. Independently verify persistence, access and retrieval as applicable. No helper implicitly publishes or deploys.
- The command-line interface reads the invocation from standard input and suppresses the raw payload in its JSON response unless explicitly requested with `--include-payload`.

Example inventory and synthetic fixture commands (no network):

```sh
python skills/qa-universal/scripts/adaptive_initializer.py --inventory
printf '%s' 'GOD × GENIUS × PERFECT × OPTIMIZE100 {Example report}' | python skills/qa-universal/scripts/adaptive_initializer.py
python -m unittest discover -s skills/qa-universal/tests -v
python skills/qa-universal/scripts/quality_optimizer.py self-test
```

The optional neural candidate is `skills/qa-universal/scripts/adaptive_learning.py`. It accepts only an approved structured JSON array of project-group hashes, binary reviewer decisions, the established numeric score features, and hard-gate flags. No real training dataset is bundled. Bounded synthetic fixtures verify repeatability and held-out evaluation mechanics only; no production accuracy or user-specific model is established.

## Revision and release

Apply this contract through AGENTS.md and the shared quality orchestration contract once per authorized Function invocation; use the [artifact retrieval gate](artifact-persistence.md) for actual linked artifacts, the existing [shared quality policy](function-quality-orchestration.md) and KARMA for QA. Preserve specialist definitions and scripts; no mass replacement of existing manifests. Installation in any personal, provider-managed, or external runtime is a separate step and requires actual host-level verification. The public Git repository contains code and synthetic tests only, not user requests, financial/medical data or learned weights.

Use [the canonical local ledger contract](../../karma/references/local-ledger.md) for the optional local evidence sink. A dedicated neural model may be reviewed only after approved real feedback shows independently measured improvement. Record changes, test output, exact commit and remaining blockers in the sync ledger.

## Release-test deferral handoff

For authorized release work, resolve ADMIRAL/W/VE and the [shared release test-deferral contract](release-test-deferral.md) through the existing run ID, not a new dispatcher. Only a live provider adapter can establish a current clean candidate; an initializer plan by itself is never proof of readiness.

For an explicit A/ActiveTask/AT invocation, use the [DON model](../../don/references/model-contract.md) and [A controller](../../a/references/adapter-contract.md) once. Scope and graph are host-discovered, not derived from catalog membership; unverified or failed candidates take priority. Do not grandfather a PASS whose context, run set or live evidence has changed.
