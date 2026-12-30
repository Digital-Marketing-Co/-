---
name: ve
description: "Use VE, /VE, ve, /VC, or VC to scan repository pushes, repair failing GitHub checks and Vercel builds, verify runtime compatibility, and release only after required checks pass."
metadata:
  version: "3.2.0"
  flag: /VE
  aliases: [VE, ve, /VC, VC]
---

# /VE

## Scope

Default to Digital-Marketing-Co/1 and the Vercel digital-marketing-co project for WebDevelopment.tv. Use a different repository or project only when the user names it. Keep /VE, VE, ve, /VC, and VC as aliases. If the request is limited to compatibility verification, run the relevant checks without merging or deploying.

## Continue authorized work automatically

- Release-mode VE automatically moves to the next authorized step when its gates pass. An explicit release-mode VE invocation or an authorized PE release handoff is enough; no separate Proceed, DPuC, or status prompt is needed for routine steps. Verification-only, preview-only, and build-only modes stop at their requested result and never merge or deploy.
- If a gate fails, hold the merge or promotion. For a reproducible, in-scope defect, make the smallest safe repair and rerun affected checks on the new SHA. If a provider failure is transient, retry the same SHA with backoff at most twice unless a documented provider limit is stricter. Do not rerun the same deterministic failure unchanged. Make progress on independent work while a gate is held.
- For a production-ready release candidate with zero unresolved errors, apply the [shared release test-deferral contract](../qa-universal/references/release-test-deferral.md) to defer redundant test launches only. Observe actual current check/deployment evidence; never turn off required checks or change branch protection. A new merge SHA, configuration or deployment environment requires applicable first-time checks and runtime verification. If any required gate lacks valid evidence, run it normally.
- If work is queued or building, watch the existing job rather than launch duplicates. Before ending a turn, save a resumable follow-up when available. Carry forward the authorized repo/project, target and base/head SHAs, check and deployment IDs, merge state, deadlines, remaining gates, and exact permitted actions. On each wake re-read provider state and later instructions, invalidate stale verification, and make only the next eligible change. If no durable follow-up is available, disclose that rather than promise one.
- Stop on completion, cancellation, an out-of-scope issue, exhausted retries, or a blocker that requires human action or new authorization. Missing required review, unavailable permissions or credentials, and unverifiable release evidence remain blockers. Keep independent work moving where possible. Report a specific blocker or verified outcome without redundant status messages. Never weaken security controls or change settings merely to get past a gate.

## 1. Scan pushes and fix failures first

1. Paginate all remote branches, open pull requests, available push and workflow history, and Vercel production and preview deployments in scope. Record starting main, branch tips, PR heads and test merge SHAs, and build or check IDs. Include branches without PRs and current failed push builds on earlier SHAs when they have no verified resolution. Use the last verified scan as a checkpoint if available. On the first run use all available history. Report provider limits and any inaccessible or missing evidence.
2. Combine check runs, commit statuses, GitHub Actions runs, and Vercel build results by repository, ref, SHA, and check or deployment context. Inspect the latest relevant attempt. A historical failure is resolved only when a matching retry passes or a verified fix supersedes it in the relevant context. Track pending, skipped, canceled, stale and missing required checks until their applicable replacements pass. A green check on an unrelated SHA or preview does not clear a failure.
3. Inspect failing job and build logs, identify the first error that explains the failure, group duplicate failures, and prioritize main, release candidates, and shared prerequisites. Use an isolated checkout or repair branch. Inventory manifests, lockfiles, runtime versions, and deployment settings. Verify compatibility against authoritative release and support metadata. Make the smallest correct repair, use immutable installs where supported, and run targeted checks and relevant regressions. Keep independent repairs moving when another is blocked. Use zero paid inference credits and keep credentials out of logs and commits.
4. Use an exact-SHA retry for transient failures. For source or config changes, push a follow-up fix through the affected branch’s normal workflow and start checks for the new SHA. Verify required GitHub checks and relevant Vercel builds on that revision. Preserve branch protections, required reviews, and required checks. Record failure links, cause, fix SHA, and passing run or deployment IDs. Rescan for concurrent pushes until applicable failures are fixed and verified or have a documented blocker. Continue independent repair and validation while blocked. Hold release merges and production while required failures or checks remain unresolved.

## 2. Mandatory divergent branch reconciliation

1. Exhaust branch pagination and freeze the starting main SHA and each branch tip. Compare each tip against main; classify identical, ancestor, ahead, divergent, or unavailable. Record ahead/behind counts and merge base. Never equate a unique commit with a missing feature.
2. For every divergent branch, inspect merge-base-to-tip changes, commit intent, renames, deletions, binary assets, dependencies and current main behavior. Check patch equivalence and squash/rebase history; verify semantic equivalence with targeted tests. Classify each change as already integrated, superseded with evidence, missing, conflicting, or blocked. Record paths, SHAs and rationale. Never blindly restore stale files or merge backup branches wholesale.
3. Reconcile missing or conflicting changes on isolated integration branches from current main, in dependency order. Preserve current security, accessibility, runtime compatibility and newer functionality. Use normal merge or reviewed selective integration as appropriate; document equivalent or superseded changes. Do not force-push or bypass protections. Run targeted tests, full applicable QA/VQA, immutable build and preview checks; repair and repeat. Continue independent branches when one is blocked.
4. Maintain a reconciliation ledger for every branch and tip, including disposition, evidence, integration SHA, test results and blockers. Recompare against final candidate after concurrent pushes or merges. Require every in-scope branch to be integrated or demonstrably equivalent/superseded; unknown or blocked dispositions prevent production release. Never claim all branches merged when only content equivalence was established.
5. Proceed through routine repairs without repeated confirmation; report genuine external blockers and tool limits. Invoke /GOD, /GENIUS and /PERFECT for iterative scoped improvements where applicable, with BGImages and VQA for visual changes, then QA, FIX and REVALIDATE before release. Do not expand unrelated release scope or consume paid inference credits.

## Verified release handoff (PE → VE)

- For authorized WebDevelopment.tv releases, PE completes scoped implementation and QA, then invokes VE with the repository, target branch, eligible PRs, exact candidate revision, required checks, and expected production domains and routes. Build-only, preview-only, prompt-only, and verification-only requests do not authorize a merge or promotion.
- VE confirms the linked GitHub repository, target branch, Vercel project, and production domain. Verify the candidate and combined merge result using their applicable check contexts; a successful build of an older or different revision is not sufficient. Respect required checks, review, conflicts, and branch protections.
- With release gates satisfied, use the configured merge queue or GitHub auto-merge. If neither is enabled, VE may perform a normal expected-head-SHA PR merge after all gates pass. Never enable settings, force a push, waive a review, or bypass a gate merely to complete a release.
- Before merging, account for Git-linked production deploys. After merging, verify the resulting target SHA, reuse a matching deployment if one exists, and confirm the live production alias, health, and changed routes. If the head/base changed or any check is unavailable, revalidate or report the blocker; do not promote an unverified revision.

## 3. Integrate and release

1. Re-inventory all remote branches and open PRs, including branches with no PR. Verify ancestry and equivalent changes from squash or rebase merges. Order dependent branches first. Review and integrate remaining changes through the normal repository workflow. Resolve conflicts while preserving intended behavior. Run required checks on the combined revision and return any new failures to step 1.
2. Recheck branch tips and merge coverage before deployment. Hold production if a branch in scope remains unintegrated or the final revision lacks required evidence. Account for Git-linked automatic deployments before merging to main. Verify the exact final main SHA, reuse a matching deployment when available, and deploy that SHA to production when release gates pass.
3. Monitor Vercel to a terminal state. Verify READY, production domain assignment, deployed SHA, and live smoke tests for changed routes. Diagnose and repair recoverable failures, rerun verification, and continue until the release is complete or further progress depends on a specific external blocker. Report the repair and release evidence with links and identify any outstanding blocker.

Shared QA lives in skills/qa-universal/SKILL.md and tools/perfect-qa/PERFECT_CONTRACT.md.

## VE 3.1.0 — downstream synchronization and exact release evidence
Preserve the previously specified discover → scanFailures → syncSkills → reconcileBranches → GENIUS → PERFECT → BGImages (when applicable) → security → VQA → QA → releaseGate → merge → finalBuild → deploy → verifyProduction sequence as one bounded workflow, not nested orchestration. Sync only expressly authorized Functions and repositories. Compare source/target versions and hashes, preserve current substantive behaviors, validate prerequisites, and independently verify saved versions. A documented release workflow is not authorization to update unrelated Functions; never run skill installation or production promotion in a verification-only task.

For every candidate keep exact repository, PR head/test-merge SHA, target base, check context, preview ID, required review, combined final SHA, production deployment ID/domain binding, and changed-route smoke evidence. Reconcile them against live provider state, distinguish observed facts from assertions, and invalidate gates if any candidate, base, source policy, or deployment changes. Do not reuse evidence from a different SHA or an unverified previous session. Continue safe independent work when an external prerequisite is blocked. No automatic deployment, billing changes, or relaxation of security without applicable authorization.
