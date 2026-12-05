---
name: parallax
description: Produce a shareable image and frame-by-frame holographic video with continuous depth and an interactive gyroscope view for both.
version: 3.0.0
---

# /parallax — Continuous Depth for Image and Video

## Invocation and default files
/parallax [source] [target: both | image | video | interactive web | layered assets | iOS wallpaper] [depth_layers: up to 256] [gyro sensitivity]. Default to the latest applicable user-supplied still or video, both media outputs, and the last explicitly selected aspect ratio for revisions. Honor explicit limits on format, motion, style, and delivery. For a still source, render the image and an animated depth sequence from the same scene. For a video source, derive the still from the user-selected moment or a representative stable frame, and process the whole requested video.

| Deliverable | Default behavior |
| --- | --- |
| Image | Export a high-quality JPEG or PNG for transparent output. Use the neutral view by default and keep the subject and composition faithful to the source. |
| Video | Export an iPhone-friendly MP4 (H.264, yuv420p, AAC when audio exists, fast-start). Render each output frame from the depth scene with the selected holographic treatment baked into this playback copy. |
| Interactive viewer | Provide image and video modes with live tilt for each, using shared depth, framing and controls. Package the required assets with the viewer and provide a secure top-level preview when available and authorized. Include links to the image and MP4 wherever the viewer is delivered. |

The live gyroscope belongs to the viewer. The JPEG/PNG is a still, and MP4 playback in Photos follows its rendered camera path. Verify any dedicated native spatial format on its actual player before making a device claim. If interactive delivery is blocked, still deliver the exports that passed QA and say which mode could not be tested or delivered.

## Source preservation and holographic styling
Keep the original input immutable. Apply /Perfect's current design, visual QA, and accessibility rules to the default video and its interactive counterpart. Read [the motion profile](../references/4629-electric-cyan-motion.md) from the same revision for palette, glass, reflections, aurora, volumetric light, contour accents, particles, depth rings, and low-frequency motion. Test those elements against the scene and retain the ones that improve depth and legibility. Place them at coherent depths and keep them in separable, switchable overlay passes. Preserve source subjects, geometry, exposure, and evidence. Keep the default still source-faithful and style it only when requested. Explicit clean, documentary, or style-neutral requests disable the decorative treatment.

## Depth geometry
1. Analyze source coverage, pixel dimensions, depth evidence, uncertainty, and target viewport. Preserve original colors, composition, subjects, textures, and exposure.
2. Estimate continuous normalized inverse depth d(x,y) in [0,1], where 0 is farthest and 1 nearest. Record uncertainty. Trace subpixel-aware vector contours and alpha masks using actual source boundaries, not predetermined object or scenery categories.
3. Build an adaptive depth hierarchy with at most 256 distinct useful contour layers. Split only when improving depth fidelity, silhouette/occlusion accuracy, or motion. Prefer continuous mesh warps over redundant slices; never claim that 256 layers are necessarily optimal.
4. Assign contiguous integer indices 0..N-1, ordered farthest to nearest, with stable IDs separate from indices. Reindex atomically on splits/merges. Store index, depth bounds, centroid, parent ID, mask, vector contour, alpha, transform coefficient, uncertainty, and QA status in an ordered manifest.
5. Ensure monotonically increasing depth centroids and, for comparable camera shifts, nondecreasing bounded displacement amplitude from far to near. Composite back to front; validate topology, exclusivity/alpha handling, and correct occlusion.
6. Interpolate missing pixels only where justified by existing image evidence. Do not invent unseen objects, scenery, or geometry. If reconstruction is uncertain, constrain the camera motion or reveal a transparent/neutral boundary rather than fabricate source content.
7. Implement gyro-responsive parallax with user-gesture deviceorientation permission on supported mobile browsers, HTTPS, calibration, sensor filtering, capped transforms, orientation recalibration, touch fallback, and no sensor retention. Respect reduced-motion, disable/intensity controls, and battery/frame budgets. Target smooth performance where feasible; report actual measured results.
8. Offer 360-degree horizontal and 180-degree vertical camera navigation only if source coverage or verified multi-view geometry supports it. A single flat image cannot supply faithful unseen reverse views. Constrain rotation to covered angles rather than synthesizing unauthorized scenery. Never imply that interactive web gyro behavior works as a live iOS system wallpaper.
9. Iterate contour → depth → split/merge → index → render → inspect → refine until two consecutive QA passes show no material improvement. Check halos, tears, disocclusions, duplicated pixels, geometry, ordering, crop safety, performance, permissions, accessibility, and source fidelity.

## Frame-by-frame video and continuous depth
- Decode and process the full frame timeline in presentation order. On moving footage, track contours and motion between frames, propagate depth only where correspondence is reliable, and estimate each output frame's depth using its image and temporal neighbors. Keep depth scale and far-to-near ordering stable within each shot. Reset at cuts and use confidence-aware interpolation for intermediate samples, occlusions, and newly visible regions. Preserve motion and audio timing, including variable frame rate and sync where present.
- Use continuous subpixel spatial interpolation in smooth regions and edge-aware boundaries at true occlusions. Review the strongest smooth displacement that source coverage supports. Lower it locally where depth is uncertain, thin edges are unstable, or the warp exposes unsampled pixels. Reject depth banding, foldovers, doubled contours, flickering edges, unstable reflections and mismatched lighting.
- For a still-derived clip, render every frame of a smooth camera path from the same continuous depth field. Default to a gentle loop with matched endpoint position and velocity. For existing video, preserve the requested duration, framing, and audio. Report delivered resolution, frame rate, duration, and any interpolation. Use a timebase that preserves source timing and verify the actual encoded media.
- Drive live video warp from a clean, unwarped playback track and depth matched to the decoded video timestamp. Re-sync on seeks, loops, stalls and visibility changes. Apply a single camera displacement per displayed frame. In tilt mode, calibrated sensor input replaces the authored camera motion. Playback time and audio continue normally. If live depth for a video frame is unavailable, use the underlying frame until synchronized depth returns.

## Continuous-depth interactive delivery
- When continuous depth is requested, render from a smoothly interpolated per-pixel depth field. Use layers only as optional exports or to handle clearly supported occlusion boundaries. Report depth precision separately from discrete layer count. For broad aerial terrain, use source features to estimate relative depth and label it as a visual estimate.
- Apply bounded displacement in the requested aspect ratio. Keep the neutral frame aligned to the original crop. Limit edge travel and check representative full-strength extremes for foldovers, unintended cropping, and exposed pixels.
- Supply a self-contained HTML file for a still viewer, and provide a viewer with packaged assets for video when embedding is impractical. Embed the source and depth map, start with a static fallback, and expose an intensity control, neutral reset, and keyboard and touch alternatives. Ask for orientation permission only from a user gesture in a supported secure context. Calibrate from the first usable reading, reset on orientation changes, stop listening when disabled, and provide a timeout and fallback for missing or denied sensor data. Honor reduced motion on entry.
- Test neutral, opposing tilt directions, recentering, permission denial, missing sensor events, and manual controls. Report simulated sensor verification separately from physical iPhone verification. A local file preview can restrict scripts or sensors. Use a secure top-level preview where available and authorized.

## Output and verification
- Deliver the image, MP4, and viewer by default. Link each available file and state which outputs were verified.
- Depth map, ordered vector masks/layers, and machine-readable manifest when actually generated.
- Actual layer count, coverage limits, sensor implementation status, QA evidence, unresolved uncertainties, and explicit distinction between working assets and specifications.
- Decode exported media, check aspect ratio and playback, and inspect the first, middle, last, cut-adjacent, and highest-displacement frames. Test both interactive modes for permission granted and denied, missing readings, calibration, reduced motion, keyboard and touch. In video mode also check playback and seek sync, overlay toggle, and independent camera control.
- Do not claim files, real-device tests, commits, deployment, or native spatial wallpaper compatibility unless verified.

## References
- https://developer.mozilla.org/en-US/docs/Web/API/Device_orientation_events/Detecting_device_orientation
- https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion
