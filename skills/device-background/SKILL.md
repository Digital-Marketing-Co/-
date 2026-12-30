---
name: device-background
description: Create or configure cinematic, photorealistic device backgrounds, wallpapers and continuous-depth parallax for sensor-capable or static devices. Invoke DeviceBackground, DBG or DevBG (case-insensitive, optional / or @), or use when BGImages, HOLOVERSE, PARALLAX or GLOBAL needs a device-adaptive background.
---

# DeviceBackground ∞ — 2.0.0

Use one shared execution graph with PE, GOD, GENIUS, PERFECT, BGImages, PARALLAX, HOLOVERSE, H∞, GLOBAL and applicable QA, FixAll, OPTIMIZE100, COMPLETE100 and BX capabilities. Resolve actual installed/canonical versions; do not pretend names execute unavailable tools. Maintenance requests update the Function; do not execute the example scene briefs.

## Invoke and configure

- Interpret DeviceBackground, device-background, DBG and DevBG with case-insensitive command matching, optional single slash or @. Preserve original arguments, case-sensitive source paths and text. Reject collisions. Version 2.0.0 retains the earlier default iPhone 16 Pro Max, 1320 × 2868 portrait or 2868 × 1320 landscape, highest practical resolution, photographic/optical fidelity and dynamic/static branches.
- For an interactive prompt, use the packaged [configurator](assets/configurator.html) (self-contained HTML; no network or tracking). It creates a copyable generation brief and downloadable configuration, supports local image and aligned depth-map previews and static PNG crops. It is not an image-generation service. On unsupported viewers provide the configured brief directly. Use the neutral approved navy/cyan tropical visual direction unless the user chooses another style; ask only unresolved consequential choices.
- Select device category/model, manufacturer, OS, exact target dimensions, orientation(s), scene, motion mode, intended output format, sensitivity, depth target, reduced motion, provenance and optional GLOBAL metrics. Accept other devices and unknown capabilities; verify before deciding support. Use [workflow and integration contract](references/workflow.md) and [seed data](assets/data.json).
- Generate original scene imagery using an authorized available image generator or user-provided source, respect user budget, and preserve the immutable RGB master. Prefer realistic photography, continuous foreground-to-infinity depth, believable materials, lighting, color, texture, natural optics and distortion-free composition. Avoid baked-in text, excessive sharpening, artifacts and misleading labels. Use the chosen model only if explicitly requested and available.
- For static output, optimize independently: composition, safe areas, display gamut, pixel dimensions, orientation, compression, optical depth and usable contrast. Export verified PNG or JPEG as appropriate; do not label upscaled pixels native capture or promise native motion.
- For dynamic output, invoke PARALLAX for continuous inverse-depth estimation with uncertainty and adaptive edge-aware mesh/contours, optional aligned surface normal/segmentation/occlusion maps, source-supported overscan and reconstruction, bounded motion and artifact inspection. Prefer a verified depth estimator or aligned user depth. If depth cannot be established, return the static image and indicate what dynamic component is blocked. Single-view depth is inferred, not measured geometry. Do not invent reverse viewpoints or hidden objects.
- Use browser device orientation (fused orientation, not absolute translation) with user-gesture permission in a secure context. Calibrate neutral, quaternion-relative rotation, screen orientation remapping, clamped travel, smoothing, fallback controls, disable/recenter, reduced motion, no sensor logging. Render only covered viewpoints. The included WebGL demo consumes an aligned grayscale depth map and uses bounded inverse image warp; it is not an occlusion-complete renderer or native iOS wallpaper.
- Identify native OS spatial wallpaper, static export, compatible interactive viewer, or development assets separately. Verify actual OS and device support from primary documentation; if unavailable mark unknown. Automotive displays default to static while moving.

## GLOBAL and versioned data

Use the seed geographic code registry and [data contract](references/workflow.md#global-data). Extend from authorized primary sources; classify countries, territories and special subdivisions where evidence supports it. The seed is 249 ISO entries plus WORLD, not a verified recovery of a historical 262-entry manifest. Import only comparable, dated observations with a source URL, scope, metric, unit and coverage. Keep installed base, ownership, active users (DAU/MAU), downloads, engagement time, web traffic, OS share, app usage rank and hardware capability distinct. Rank volumes descending; ordinal rank ascending. Never rank missing data or mix denominators, dates, platforms or sampling frames as equivalent. Discover manufacturers/models, OS/display specs, sensors and app categories from verifiable sources; no guessed popularity. Keep missing values explicit and preserve past snapshots. No scraping private or licensed data without authorization.

Run deterministic validation and merge:
`python3 scripts/registry.py validate assets/data.json`
`python3 scripts/registry.py merge assets/data.json incoming.json updated.json`
`python3 scripts/registry.py rank assets/data.json WORLD web_traffic_share 2026-11 platform-comparison`
`python3 scripts/registry.py resolve @dEvBg`

Regenerate the standalone configurator after any seed-data change using `python3 scripts/build.py`. Run `python3 -m unittest discover -s scripts -p 'test_*.py'` and browser interaction checks (install the Playwright and Pillow versions in the scoped DeviceBackground Browser QA workflow, then run `python3 tests/browser_smoke.py` from this skill directory). Test sensor permission denied/missing, reduced motion, orientation, manual motion, local image/invalid depth, static exports, data empty states, accessible controls and responsive layouts. Verify the actual artifact, not just the prompt. Measure quality and performance on the real device before claiming optimality; use source-matched image, video, interactive and device installation tests only when those outputs are requested.

## Release

Apply the [quality profile](references/quality-profile.md) and [evaluation cases](evals/quality-cases.json). Preserve source/version, provenance, requirements, tests and known limits; version schema/data/renderer independently and retain old snapshots. Apply semantic versioning to Function (patch fixes, minor additive changes, major breaking revisions); bounded QA and visual QA with revision-appropriate revalidation. Report specified, implemented, tested, integrated, deployed and physically verified separately. Persist deliverables through an authorized artifact provider; never claim external runtime integration, device testing, complete research, paid data access or a production release without evidence.
