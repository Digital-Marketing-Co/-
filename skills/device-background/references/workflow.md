# DeviceBackground 2.0.0 — workflow contract

## Device discovery and rendering

1. Resolve prior instructions and accepted assets. Preserve RGB originals and descriptions. Inspect hardware/OS documentation, viewport aspect, resolution, refresh, color space, safe UI areas, motion support and platform wallpaper restrictions. Separate physical panel pixels from CSS pixels and rendered resolution.
2. Prioritize categories only using comparable observed usage metrics. A traffic share is not a count of devices. Treat the unranked category taxonomy as extensible; discover other manufacturers/models using authoritative specifications and append stable IDs.
3. Compose a cinematic scene with intentional foreground, middle and far background, true-to-scene perspective, detailed microtexture, illumination, atmospheric perspective, clean contours, physically plausible shadows and reflections. Supply native-sized outputs where possible; label interpolation.
4. For spatial mode, preserve RGB + aligned continuous inverse depth (near white/far black), precision, confidence and uncertainty. Use edge-aware depth refinement and mesh sampling, normals/segmentation and occlusion masks only when supported. Reconstruct missing pixels only with source justification. Restrict displacement at uncertain thin silhouettes, use overscan and reject holes/foldovers. A single image cannot prove metric depth or the hidden world.
5. Runtime: user-activated permission, secure origin, calibrated relative quaternion, screen-axis remapping, bounded yaw/pitch/roll, adaptive damping, recenter, reduced motion, static and touch/keyboard alternatives. Do not integrate acceleration into unsupported claims of absolute XYZ translation. Stop sensors upon disable or loss of visibility. Separate estimated depth from optical holography.
6. Validate paired portrait/landscape crops, imagery, color and edges, use-device motion envelope, privacy and resource budgets. The included local preview is bounded depth reprojection, 8-bit sampled depth texture, no independent hidden surfaces, no newly reconstructed imagery or real native wallpaper installation. Higher precision and occlusion-aware multi-view geometry are production requirements when justified and available. Static downloads are neutral source crops, not guaranteed original optical detail at output size.
7. For image generation, send the chosen scene and brief to an authorized available image tool. Do not represent the browser configurator itself as a photorealistic AI generation model.

## Global data

The seed has one geographic registry and append-only observations. ISO 3166-1 alpha-2 codes (249 entries from installed iso-codes data) are not a sovereign-state list. WORLD is aggregate. Add verified special codes as needed, with provenance, and reconcile historical manifests separately.

Observation keys: `geo,metric,period,scope,subject,source`. Required: nonnegative finite value, unit, source HTTPS URL, retrieved (ISO date), coverage string, status (observed or estimate). Values are never silently overwritten: identical records are idempotent; changed observations require a distinct source/revision and a documented correction. Keep rank observations ordinal. Source-specific grouping prevents cross-platform and time-period mixing; ranking requires a single geography, metric, period and scope, and refuses ambiguous duplicate subjects. Different sources can be shown separately, not merged as if equivalent.

Allowed metric/unit pairs: web_traffic_share/percent, os_share/percent, ownership/count or percent, installed_base/count, active_devices/count, MAU/count, DAU/count, downloads/count, engagement_minutes/minutes, hardware_capability/percent or count, app_usage_rank/rank, app_store_rank/rank. Scope must identify comparison universe and platform; coverage documents denominator/timeframe/method. Include explicit missing state via coverage counts, not numeric zero. Data import validates structural/provenance fields; the operator must confirm the source supports each observation. For app providers distinguish observed/estimated usage and store rank; never substitute rankings for volume. The initial source snapshot contains selected geography traffic shares and sample Android usage ranks; it is not complete market intelligence.

Refresh:/GLOBAL retrieve directly relevant public ITU, national statistics, source metrics, Statcounter and verified app provider tables; inspect source and dates; normalize, deduplicate, validate, retain revisions, report coverage by metric/geography, and stop unproductive branches. Do not schedule recurring refresh or spend without separate authorization. Use user-approved licensed data only. The current file does not contain live auto-refresh.

## Integration contract

Activate only on relevant user-authorized background work. BGImages selects device-specific static or dynamic assets; HOLOVERSE receives RGB, optional depth/occlusion/normal maps and viewport/camera bounds; PARALLAX estimates and validates depth; GLOBAL provides dated metric observations; H∞ may organize the schema but must not invent physical dimensions. Respect existing site architecture, search/indexing, privacy, accessibility and native OS limitations. Shared Function rules resolve aliases and quality gates once. A host or application integration is a separate deployment and verification stage, never inferred from this package.

## Acceptance

- Preserve v1.0.0 aliases/defaults/continuous-depth requirements; test mixed case, slash/@ prefixes and intact trailing arguments.
- Configurator: no automatic sensor requests; independent manual/static option; accessible labels; responsive layout; correct device targets and user-specified pixel sizes; validate inputs. Local RGB and depth remain local, aligned sizes required.
- Data: exact dates, source scope, unique observation keys, no negative/NaN, rank integer, percentages ≤100, duplicate collision rejected, different dates retained, missing data explicit.
- Rendering: static vs dynamic behavior, permission fallback, safe crop, extreme manual motion and color/depth edge check. No actual native wallpaper or hardware performance claim without physical testing.
- Apply final revision-bound functional and visual review; log incomplete gates and retain rollback.
