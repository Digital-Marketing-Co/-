---
name: bgimages
description: "Build and verify unique AI-generated 16:16 HOLOVERSE backgrounds for every page or view of a web app, with left/right full bleed, layered parallax, and position-specific alpha feathering. Invoke as /BGI, /BackgroundImages, /BGImages, /BGImage, /BGIs, or $bgimages and their command-position casing variants."
---

# BGImages

Resolve BGI, BGIs, BGImage, BGImages, and BackgroundImages to the same function, case-insensitively, with or without a leading slash in command position. Accept an application or view scope, imagery subjects and styles, and optional motion or output requirements. Use the active application when clear. In PE or planning mode, emit a copy-ready implementation brief. When invoked to execute, inspect, generate, integrate, and verify. Editing this function does not launch an artwork job.

## Learn from approved prompt usage

Apply this workflow after the calling skill produces a brief and before generating backgrounds. Any skill can pass a brief containing its public purpose, scene subjects, placement constraints, style requirements, and approval criteria. The current brief takes precedence over learned preferences.

- When an approved history store exists, use structured prompt features and explicit art approvals or rejections. Keep private conversations, identifying details, and raw prompts out of training data. Record the model version, features, evaluation results, and selected prompt ID in the asset manifest.
- Use a small local ranking model to score candidate prompts for relevance, visual fit, and approval likelihood. Train on reviewed examples only. Split evaluation by project or view and compare with the deterministic rubric before enabling the learned ranking. Use that rubric when approved examples, a validated model, or local execution are unavailable. Report which path ran. Use zero paid inference credits.
- Rank prompt features, then write an original prompt specific to the current placement. Recheck candidate concepts and generated assets against the uniqueness and visual QA rules below. Review feedback after QA, and add it to the training set only with explicit approval.

## Build the backgrounds

1. Inventory the supplied app’s routes and independently navigable views, including tabs or modes that share a URL. Record stable view ID, content height and scroll container, subject, visual intent, art placements, and mobile/desktop focal points. Treat transient states as QA cases of their owning view. Pick scenes from the prompt’s supplied subjects and style ideas while tailoring the composition to each view’s content. When the prompt leaves art direction open, derive it from the app’s subject and existing brand. Use applicable GOD, GENIUS, PERFECT, and HOLOVERSE visual workflows. Use a still-image workflow for this function.
2. Generate original square 16:16 masters using the image generation tool. Default to at least two ordered scenes per view, including single-screen views. Use one scene only when explicitly requested. Compose neighboring scenes with compatible lighting, perspective, horizon, edge colors, textures, and low-detail transition regions. Keep text and controls as live interface elements. Store prompt, generation or asset ID, placement ID, dimensions, focal point, and delivery variants in one manifest. Reject reused assets, recrops or recolors offered as distinct scenes, and materially similar compositions across the entire scope. Compare IDs or hashes, perceptual similarity, and a visual contact sheet. Responsive encodings of a single placement share its ID.
3. Render scene images behind the interface in an isolated, non-interactive stack that covers the full width to both viewport edges. Extend the bottom scene as needed so coverage continues through the end of the view and its viewport. Keep an opaque fallback and enough overlap plus overscan for every supported crop, resize and parallax extreme. Apply bounded transform-based parallax to each scene at its own depth, then composite the vertical alpha masks in the containing stack. Preserve zero parallax with reduced-motion enabled. Keep image masks and transition geometry stable across scroll and orientation changes.
4. Set the first scene’s top and the last scene’s bottom fully opaque. Feather only the first scene’s bottom and the last scene’s top. Feather both vertical ends of intermediate scenes. For a single-scene view with no transitions, keep both ends opaque. Keep both lateral edges full bleed without horizontal feathering. Overlap adjoining scenes and coordinate their weights so combined coverage stays continuous. Independent opposing fades over an empty base usually create a visible dip; use normalized compositing or an opaque underlay matched to the seam.
5. Apply coherent HOLOVERSE depth through parallax, translucent glass, refraction-like highlights, controlled iridescence, and dimensional lighting where supported by the active design. Keep typography, charts, controls and focus indicators legible over every crop and seam. Use decorative layers with hidden accessibility semantics. Use responsive optimized assets, prioritize the first visible scene, defer distant layers, and provide a static fallback for image errors and low-performance contexts. Preserve real app functionality.

## GOD / GENIUS / PERFECT release checks

- Run functional QA for every in-scope route/view, navigation changes, direct links, expected states, interaction, data preservation, keyboard and touch behavior, build, console and network errors, fallback, and performance regressions. Reconcile all applicable current Free Website Auditor checks with its actual catalog and scoring guide. Report checks without executable evidence as unverified.
- Run a separate visual QA pass on the implemented app with screenshots or captures tied to the inspected revision. Check iPhone portrait and landscape, desktop and relevant breakpoints, reduced motion, and each view’s top, every seam, bottom and parallax extremes. Check full-width bleed, uninterrupted coverage, absence of clipping, uniqueness, contrast, legibility, focus visibility and app usability. A header-to-footer inspection is required for long views.
- Record view and asset counts, coverage against the manifest, evidence, measured regressions, and PASS, FAIL, BLOCKED, NOT TESTED or NOT APPLICABLE with reasons. Correct failures and rerun affected checks and shared regressions. Report actual scope and outcome. A prompt or successful build alone cannot verify visual behavior.

## Contextual heroes and /parallax handoff

Choose a page-specific hero subject from the actual content, page intent and
approved brand direction. Carry accurate, page-specific alt text for meaningful
imagery and truthful SEO/AIO/GEO metadata where applicable. Preserve existing
Aurora backgrounds. For any other existing hero video, preserve playback,
provide a matched poster and static fallback, and deliver a separate redesign
prompt and concept still when preparing a redesign.

Apply the current Parallax function to each eligible hero. Use bounded depth
derived from source contours. Enable tilt by default where orientation access
is supported and already granted. Where a browser requires permission, provide
a direct accessible gesture to enable it. Honor reduced motion, preserve a
manual or static alternative, and render the poster if video cannot play.
Inspect iPhone portrait and landscape, permission denial, fallback, seeks or
stalls where applicable, and record any real-device checks separately.
