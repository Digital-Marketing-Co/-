# OPTIMIZE100 · COMPLETE100 · CASEINSENSITIVE (v1.0)

This is the shared repository-level execution contract for all Functions, including
FixAll (/FA), Disabled (/D), Proceed (/P), Work (/W), PE, GOD, GENIUS, PERFECT,
ITQE, LaTeX and specialist workflows. It supplements their requirements; it does
not change prompt-only, read-only, or exact-output contracts, tool permissions,
host installation, release approval, or paid-service authorization.

## CASEINSENSITIVE

Read the live repository inventory using:

    python scripts/function_orchestration.py --root .
    python scripts/function_orchestration.py --resolve '/FiXaLl Some/CaseSensitive.txt'
    python scripts/function_orchestration.py --prompt '/OPTIMIZE100 /FA /ITQE /LaTeX /COMPLETE100'

Python 3 and PyYAML are required (already used by canonical validation).
The registry discovers manifest names, frontmatter flags and aliases, the
explicit alias registry when available, and reviewed historical body aliases.
It reports malformed manifests and ambiguous names. NFKC plus casefold is for
identifiers only; never normalize arguments, paths, quotations or user data.
Do not interpret code, quotes, URLs or paths as executable commands. A bare
identifier is recognized only as a standalone command; host-specific command
grammars require explicit integration and tests.

Preserve the exact historical case-distinguished implementations using explicit
case-insensitive names; do not guess based on capitalization:

| Conflicting token | Distinct invocation |
|---|---|
| genius | genius-wrapper; genius-improve (also GS) |
| god | god-master; god-universal |
| final | final-directive (also F); final-prompt |
| E/e | expound; exhaustive |

Ambiguous invocations stop before execution; use the explicit identity or resolve
intent. Historical 4629 redirects to PERFECT when present; the old design source
is retained as a reference. P routes to Proceed, which includes Disabled; D
routes to Disabled. No registry rewrite or alias takes precedence by accident.
The private installer may have a subset or invalid placeholders: do not claim
missing resources work or substitute a private source into a public repository.

## OPTIMIZE100

1. Snapshot scope, authorization, source versions, every requested requirement,
   task and applicable gate; one run ledger (reuse it across nested Functions).
2. Resolve explicit commands and their required dependencies; detect collisions,
   cycles, unavailable Functions and contradictory requirements. Select relevant
   optional skills, never all skills blindly. Keep prompt-only and read-only modes.
3. Recover approved baseline; PE clarifies requirements, design before assets,
   research/source registry before factual claims, then implementation.
   Parallelize only independent tasks whose adapters and resources allow it.
4. For mathematical artifacts: inventory equations, ITQE metadata and units,
   LaTeX compile/render, layout/export; on the final artifact repeat ITQE then
   LaTeX and reconcile equation coverage. For non-math, evidence-based N/A.
5. Run the artifact-specific functional, content/citation, security, privacy,
   accessibility, visual/render, performance and regression gates as applicable.
   Test early; repair a reproducible failure at its earliest point; invalidate
   affected downstream checks. A new revision requires fresh evidence; unchanged
   independent tasks can be revalidated by an adapter, never merely relabeled.
6. FixAll is the bounded shared repair callback, not recursive orchestration.
   Use a maximum of three repairs by default, up to ten if explicitly configured;
   stop on no change, missing evidence, access/cost/consent block, or exhaustion.
   Record remaining deficits. Two complete clean gate passes on the same revision
   are required; use actual independent checks, not duplicate attestations.
7. If relevant, persist and read back deliverables and verify exact revision;
   releases require separate authorization and their own current checks.
8. COMPLETE100 evaluates every enumerated task and gate. Each needs current
   evidence; N/A applies only to gates with a documented reason. Unknown, stale,
   missing, failed and blocked evidence never qualifies. Preserve exact /C
   response contract only when verified; never claim absolute absence of defects.

The local Python engine provides registry, dependency waves, callback-driven
execution and an evidence ledger. It does not execute arbitrary skill text,
install skills, infer provider capabilities, run remote workflows, verify real
visual output, or spend money. Callers implement and authorize adapters and
supply genuine evidence. Independent waves are advisory; the reference runner
executes serially to avoid resource contention. The two gate sweeps must be
performed by the supplied real adapters. Do not pass fabricated evidence.
No paid service or deployment is authorized by this contract.
