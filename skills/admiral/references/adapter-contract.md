# ADMIRAL recovery adapter

Use the existing adaptive initializer's registry and resolver at a single reviewed repository revision. Pass the catalog, exact revision, and a finite sequence of observed HTTP 404 incidents to recover_functions. Do not supply an invented catalog or treat a partial catalog as proof of absence.

The host adapter supplies:
- current_revision(): the current reviewed revision.
- cancelled(): cooperative cancellation; all callbacks must complete within host-enforced deadlines.
- authorize(path, revision): explicit authorization for exact repository resource retrieval.
- karma(incident, revision): a revision-bound PASS, FAIL or BLOCKED judgment with a nonempty sanitized evidence reference. An unknown judgment is not permission.
- fetch(path, revision): status, exact path, revision and bytes from the authenticated canonical provider. Non-200 returns do not imply permission to access another source.
- dependencies(name, revision): evidence from actual checks of declared prerequisite resources and integration. The adapter also checks bytes for the canonical manifest, companion references and engine named in the registry.
- history(identifier, revision): optional bounded search returning a revision-bound evidence judgment referencing authorized catalog, history or alternate-source inspection. This is evidence for a later repair, never an automatic restoration or grant of access.

The output reports each incident index, canonical name/path when resolved, result and stable reason code. It intentionally excludes raw payloads, response bytes, credentials and host exception text. An in-run cache shares identical authorized reads and cannot cross revisions. Repeated 404 results require a new observation, revision or alternative, not blind retries. A changed current revision invalidates results. The adapter reports RECOVERED only for resource-level recovery, not final completion of the task.

If a confirmed repair requires writing files or changing a deployment, use W's existing scoped FixAll and COMPLETE100 handlers on the verified cause; require updated inventory and revision-bound readback. Preserve prior history and original content. Never use this adapter to bypass 401/403 or to change permissions. External 404s (including domain/project routes) require the appropriate authorized provider's inventory and evidence; the Function adapter does not guess other services' endpoints.

Tests are synthetic except the optional readback fixture described in the release record. No real-data training or live automatic host dispatch is established.

For release gates, use W’s optional provider-backed readiness adapter, not the 404 recovery adapter. See the [shared release test-deferral contract](../../qa-universal/references/release-test-deferral.md). Do not equate repository retrieval with a tested release or provision a second release engine.

For multiple authorized tasks, A uses the DON data model and delegates resource recovery to this adapter and completion to W. A’s ready label is not release evidence. The shared policy requires the latest exact-run fingerprint, independent context-bound reviews and the live readback deadline before reusing an executed PASS; provider mapping and authorization remain host responsibilities.
