---
name: work
description: Discover, repair and verify all authorized completion gates using COMPLETE100 and FixAll.
metadata:
  version: "2.2.0"
  flag: /W
  aliases: [W, /Work, Work, /work, work, "@W", "@Work"]
---
# /W — Universal Completion Gate Function

Canonical: W := H{"Outstanding work"}; GATES := "completion gates".
u E u C = until errors are resolved and completion is verified, or a bounded blocker is reported.

Retain the original evidence-backed outstanding-work hierarchy: discover unfinished tasks, defects, blockers and unverified acceptance conditions, order dependencies, distinguish stale from current observations, and rediscover after changes. W now executes repair and verification by default within the active authorized task; explicit discovery-only mode retains the former read-only operation. No implicit authorization for other projects, spending, access changes, destructive operations or releases.

1. Use the shared adaptive initializer once; resolve W/Work, COMPLETE100 and FixAll case-insensitively without changing payload text. Retain the run ID, existing configuration, applicable PERFECT, QA/VQA, KARMA, artifact retrieval and BX requirements; no duplicate intake.
2. Inventory all applicable gates, stable IDs, prerequisites and the current candidate revision. Include untested conditions and do not omit blocked gates. Resolve COMPLETE100 to [Complete](../Complete/SKILL.md) and FixAll to [FA](../fa/SKILL.md). Check authority for each gate before mutation.
3. For each gate in dependency order, execute its COMPLETE100 assessment and FixAll, even when the initial assessment passes, except when the [shared release test-deferral contract](../qa-universal/references/release-test-deferral.md) proves the entire current production candidate eligible for evidence reuse. Then record the original executed PASS and a verified FixAll no-op, without launching duplicate tests. These are scoped operations, not recursive W dispatches. FixAll must preserve unrelated work and report actual repair evidence. Rediscover after each repair, and restart the ordered pass if the inventory changes.
4. Revalidate every gate on the current revision after the repair pass, including earlier gates and downstream dependencies. An eligible clean release still requires fresh provider readback, unchanged inventory and context, renewed authorization and two current independent reviews before reusing actual executed PASS evidence. Reject stale, absent or failed evidence. Require the existing terminal COMPLETE100 helper's two distinct final reviews, shared hard gates, and applicable QA/VQA and artifact readback. Do not emit a terminal success token from a partial assessment.
5. Continue within bounded rounds and inventory size. Stop on verified closure, missing authority, invalid/cyclic prerequisites, adapter failure, cancellation or exhausted rounds. Record unresolved gates and observed status. Never mark untested work complete or treat a plan or score as evidence. Zero paid inference credits.

The portable [completion gate runner](scripts/completion_gates.py) implements the control loop for authorized host adapters. It calls host-provided assessment and repair handlers and the existing shared terminal verifier; it does not independently execute arbitrary tools, install itself on a host, publish or deploy. See [adapter contract](references/adapter-contract.md). The host enforces operation deadlines, cancellation and real evidence collection. 
