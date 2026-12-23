# H∞ graph protocol (2.1.0)

## Coverage and discovery

- Scope before expanding: subject, user intent, jurisdiction/market, population, time horizon, inclusion/exclusion and source availability. Distinguish a known finite manifest from an open-world research topic.
- Generate candidate nodes via structure (parts/types), mechanism, chronology, comparisons, applications, constraints, vocabulary/synonyms, citations, alternative explanations and field-specific standards. Search the sources actually needed for the subject. Iterate, deduplicate, and record the basis for exclusion.
- For every requested entity, enumerate the same domain-relevant attributes, including missing information. Do not conflate brands, active ingredients, classes, formulations, research candidates, or discontinued entities; use cross-references.
- Maintain a work queue of newly identified material queries and a separate gap register. Revisit affected nodes after changes. Do not simply expand irrelevant cross-links or infinite synonym chains. Track depth and meaningful frontier progress, not an arbitrary node target.
- For expansive jobs, checkpoint the scoped manifest, stable IDs, source register, remaining queue and concrete next steps in the requested durable deliverable if available. Use bounded batches; distinguish scoped completion, blocked status, and literature saturation. Never ask the user to repeatedly authorize the same already authorized work, nor claim an endless background process is running.

## Graph data contract

Use a rooted taxonomy plus directed typed cross-links. Maintain a stable canonical ID independently of mutable display numbering. For machine-readable data, the helper accepts JSON with:

- `scope`: nonempty statement; `root`: canonical string ID; `revision`: string identifying the audited snapshot.
- `nodes`: objects with unique `id`, nonempty `label`, `parent` (null for root, an existing ID otherwise), `status` (pending, visited, closed, blocked), list of `sources` (registered IDs), and, for closed nodes, `closure` explaining the verification or conceptual resolution; for blocked nodes, `blocker` and `next_action`.
- `edges`: optional list of `from`, `to`, `relation`, `evidence` (established, causal, association, recommendation, hypothesis, evidence_gap, conceptual), `sources`, `basis` (how the link was supported or proposed). Causal/established claims require a supporting source. Direction and relation must be interpretable; no automatic causal inference from an embedding, network, correlation, covariance or co-occurrence.
- `sources`: list of `id`, `title`, `locator` (e.g. DOI, URL or supplied source identifier). Record authors, publisher, date, retrieval date, jurisdiction/population, study design, limitations and claim-level source mapping where relevant. An ID alone does not establish validity.
- `reviews`: list of objects `revision` and `result` (pass or revise). Two successive substantive passes on the same final revision are required for the structural closure gate. Actual reviewers must manually verify contents, sources and calculations; do not invent the reviews. Blocked nodes remain open; audit completion is not universal factual completeness.
- Optional attributes: relation weight (only with defined calculation), importance, evidence class, confidence narrative, numerical value, unit, as-of date, comparator and uncertainty. Never invent scores or claim to have trained a model.

For small prose hierarchies, use the same conceptual ledger without cumbersome JSON. For large/interactive graphs, use the helper's `audit` command and fix defects. Source verification is a separate responsibility, not a JSON schema check.

## Ranking and inference

- Interpret direction precisely; ask only if an ambiguous ranking would materially mislead. Define a reproducible measurement, currency/unit, source date and denominator. Normalize units from verified inputs; separate estimates, ranges and missing figures. Preserve tie and unknown categories. Avoid ranking subjective beneficialness without clear criteria; explain trade-offs.
- Never substitute popularity, correlation or model similarity for impact or causal certainty. Distinguish measured ranking and qualitative research prioritization. Use scenario or sensitivity analysis for uncertain multidimensional weights; state assumptions.
- Use ML only if a usable free/local method exists and the task benefits. Classify into domain categories, propose relation candidates, cluster synonyms, or flag anomalies. Normalize/record training or provenance, limitations and validation if relevant. Require independent evidence review before promoting a candidate to a factual edge. If unavailable, explicitly describe the deterministic semantic/search fallback; never assert hidden training occurred.
- For a multidimensional model, define dimensions and units before encoding. Distinguish feature matrix from adjacency tensor; for example relation-type × source node × target node, or time × entity × metric. A graph layout is not a tensor computation. Covariance/correlation requires meaningful, aligned observations and does not establish causality. Do not calculate from synthetic or missing real data unless clearly labeled illustrative.

## Domain coverage lenses

Select only relevant dimensions; the following are completeness prompts, not claims.

- Medicine/pharmacology: class, active ingredient, formulations and route, dose/strength only when appropriate and verified, mechanism, indications, region-specific regulatory and market status, effectiveness including time horizon and identical comparator, adverse effects and major contraindications, interactions, relevant population and limitations, reversibility/duration if applicable, clinical guidelines, investigational vs authorized status. Use current official regulator, authoritative public-health guidance, prescribing information and high-quality evidence. Do not issue advice beyond applicable safety requirements. If a user asks about birth-control pharmaceuticals, include class/ingredient/route cross-index, combination components, nonhormonal and emergency methods, implant/intrauterine drug delivery where relevant, and status distinctions; separate devices without a drug and investigational products. Do not merge incompatible effectiveness measures or present a single number for distinct formulations.
- Natural sciences: definitions, units, conditions, theory/derivation, measurements, uncertainties, mechanisms, validation, applications, exceptions.
- Legal/policy: jurisdiction, governing statute/regulation, effective date, authorities, interpretation, status and limitations; differentiate proposals and binding rules.
- Financial/market: geography, date, currency, valuation basis, conversion source, nominal/real distinction, uncertainty and risk; do not rank without a comparable observation.
- Software: environment/version, APIs and aliases, constraints, dependencies, edge cases, reproducible examples, test evidence and security status.
- Social research: relevant populations, comparable definitions, study design, confounding, causal limits, competing explanations, ethical considerations and evidence gaps.

## Projection and accessible user experience

For an interactive/visual graph deliverable (not mandatory for a simple answer), present an original simulated 3D/holographic option when feasible, with navy/deep teal background, tropical bioluminescent cyan #51FFE2, green #80FF9E, blue #51DFFF, other natural accent hues, translucent surfaces and restrained Aurora-style motion. Keep content legible; use contrast-tested text and labels/patterns in addition to color. Avoid excessive strobing, motion or busy layering. Default to a useful 2D/static alternative. Do not prioritize decorative content over the evidence.

- Provide equivalent keyboard and touch controls, clear focus states, accessible graph/table navigation and evidence panels, optional reduced motion, accessible names, readable targets, search/filter, branch expand/collapse, zoom/pan, reset centering/orientation/zoom, and responsive portrait and landscape layouts optimized for iPhone. Target WCAG 2.2 AA; claim compliance only after appropriate audit.
- Use optional device orientation/compass only when a real browser/app can supply it; require an explicit enable action and consent, feature detection, calibration, permission/denial handling, and immediate off/reset controls. Prefer quaternion/orientation math and bounded filtering when implemented. Allow equivalent manual touch/keyboard controls, even when denied or unavailable. No sensor data leaves the device by default. Never claim true optical holography or verified sensor coverage without implementation and testing.
- Test static and dynamic fallbacks, mobile layout, no clipped/overlapped data, all node labels, accessible focus and interaction; report browser/device testing that was actually performed. Use BGImages only when a visual is relevant, preserve existing Aurora backgrounds in authorized edits, and do not require paid credits or unrelated deployment.
