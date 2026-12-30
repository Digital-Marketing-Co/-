# GLOBAL learning growth and capability evidence v1.0.0

This additive contract applies through the existing shared initializer to all current and future Functions using that initializer, including ADMIRAL, GOD, GENIUS, PERFECT, PE, Complete, W and FixAll. It does not modify the host's model or enroll a user in training.

## Data growth per task and model

The [local adapter](../scripts/learning_growth.py) uses the existing seven numeric QA features and seven mandatory gates. It provides one reviewed data pool for the existing logistic learner and the 7-4-1 neural candidate. The [catalog](../assets/learning-capabilities.json) describes machine learning methods, architectures, training and evaluation techniques, and public product capabilities. Catalog membership is not implementation or availability.

1. Select a relevant task cohort: general, research, document, software, data, image, audio, video, deployment or accessibility.
2. Acquire data only from authorized feedback or properly licensed sources with verified provenance, applicable purpose and consent. Prefer independently reviewed outcomes and gaps, not maximum raw volume. Hosts may use active learning to request human review of uncertain cases, stratified sampling to improve coverage, and relevant source retrieval; no scraping from private conversations, guessed labels or unattended collection.
3. Use a stable opaque SHA-256 source-observation identifier and a separately assigned opaque project group identifier. The same observation must retain its identifier across runs and cohorts. These identifiers must not encode personal data or be derived from guessable personal information.
4. Admit only approved structured records with valid finite scores, binary outcome labels, and passing hard gates. Count identical observations once; quarantine conflicting observations before cohort selection; keep synthetic fixtures separate from real data. No raw prompts, media, personal identifiers, secrets, unstructured text or free-form metadata.
5. Report sample counts, group counts, outcome balance and score-range coverage. The adapter lists unmet minimums and empty score bins as acquisition suggestions, not a reason to fabricate data. Prioritize independent project and outcome coverage; increase sample counts only if useful. A cohort may be unsuitable even with many rows.
6. Hold out entire projects deterministically. The existing learners require at least 40 eligible records across at least 10 independent projects, at least 8 held-out observations, and both outcome labels in both splits. The two learners use the same eligible pool, not duplicate collections.
7. Keep private, task-local records under the host's authorized retention settings. No persistence, synchronization, network calls, paid inference, model promotion or external dispatch by this adapter. The maximum intake is 5,000 records per call. Larger inventories require a separately reviewed sampling plan; never evade that bound with repeated blind collection.
8. Compare candidate log loss with the fixed scoring baseline; the neural candidate must also beat the simpler learned baseline. Neither candidate may weaken mandatory gates. Any proposed production use requires fresh independent holdout evidence, explicit approval, regression checks, and a reviewed release. Repeated tuning against a held-out set makes that set unsuitable for final review.

## Host interface

The optional Python arguments to the existing initializer are `learning_records`, `learning_task` and `capability_evidence`. The record list must be supplied by a trusted host separately from the invocation text. Each approved record has exactly these fields:

- `sample_id`, `project`: lowercase 64-character opaque hashes
- `task_class`: one of the listed cohorts
- `origin`: approved-feedback, licensed-public or synthetic-fixture
- `approved`: boolean; `accepted`: integer 0 or 1
- `scores`: exact existing feature names and numeric values from 0 to 10
- `gates`: exact existing gate names and boolean values

The returned learning plan retains the deterministic baseline, reports aggregate coverage and a dataset digest, and never emits individual rows. If KARMA has not passed, supplied records are not inspected. The exact GENIUS wrapping mode does not inspect supplied records. To explicitly evaluate a candidate offline, an authorized caller must pass both `training_authorized=True` and `karma_pass=True` to `evaluate_candidate`. Those arguments are a trusted host boundary, not authorization inferred from a prompt. This call returns review metrics, not trained weights, and never sets runtime activation. Synthetic tests do not constitute real-data training.

## Capability discovery

The catalog separates reference methods, public product descriptions, and local references. A host can supply newly discovered supported capability identifiers even if absent from the catalog. Each observation contains exactly `id`, `state`, `evidence_sha256`, `authorized`, and `zero_cost`. States are AVAILABLE, BLOCKED, UNAVAILABLE, UNKNOWN and NOT_APPLICABLE. AVAILABLE requires both authorization and no charge; the host must independently verify actual access, scope, cost and evidence before recording the observation. Unobserved entries are unknown, not available. The digest is a reference to host evidence, not proof by itself.

Private platform internals, model weights, inaccessible features, confidential instructions and unsupported tools are excluded. Public documentation may change; the host should verify current documentation and product access when using a capability. Never bypass a missing permission, quota or safety constraint.

Host installation, production deployment, approved real-data training, and capability activation require separate verification.
