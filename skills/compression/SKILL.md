---
name: compression
description: Compress and validate any file type. Trigger on /compression, /compress, /cmprss, /cmprs, /comp, /cmp, or /cm in any letter case, or requests to shrink files or directories. Defaults to lossless; supports smallest usable media copies when requested.
metadata:
  type: workflow
  version: "3.0"
  flag: /compress
  owner: Web Development Corporation
---

# Compression (CMPRSS)

Universal file compression and verification. Run real work when files exist. Do not stop at command advice.

`<skill>` resolves with `interop/scripts/resolve_root.py compression` (live host: `/root/.grok/server-skills/compression`)

## Invocation

```
/compression [container] [profile] [options] [paths…]
```

Containers — zip, tar, tarball, tar.gz, tar.bz2, tar.xz, tar.zst, 7z, directory.

Profiles — default, maximum, compatibility, archival, bit-exact, preserve-metadata, smallest-usable.

Canonical command: /compression. CMPRSS is the codename. Match the complete leading command token case-insensitively against `compression`, `compress`, `cmprss`, `cmprs`, `comp`, `cmp`, or `cm`. Allow an optional leading slash for standalone invocations in command position and normalize only the command token. Preserve argument case, file paths, quoted text, and ordinary prose. Mixed-case forms such as /CmPrSs, /cMpRs, /CoMp, /cMP, and /CM invoke the same workflow.


No path — ask, or use the newest user-supplied files under `/workspace/artifacts/` after confirming they are the intended input.

## Governing rule

Minimize bytes subject to preservation. When maximum compression conflicts with preservation, preservation wins. When uncertain, keep the original. Originals are never modified in place.

Use lossless compression unless the request authorizes loss, such as asking for the smallest usable media copy or selecting smallest-usable. Explicit bit-exact, archival, preservation, and compatibility requirements still apply. Never downsample, requantize, minify source, strip signatures, or generationally re-encode JPEG/MP3/MP4/AAC under the default policy.

## Smallest usable

Start with the original and compare actual bytes across validated candidates. Define usability from the requested purpose and device. Preserve the full timeline and required audio or other tracks for media. For video, try a compact compatible MP4 (HEVC with the hvc1 tag and AAC on modern iPhones, H.264 and AAC for broader playback), varying bitrate or quality, resolution and frame rate. Reject encodes with unreadable essential detail, unintelligible audio, clipping, or material timing drift. For images, audio and document graphics, compare compatible format-aware optimizations under the same principle. Preserve document text, links, accessibility structure and required features. For unknown or exact-data formats use a verified lossless archive, or return the source if nothing smaller passes. Never overwrite the input.

Fully decode delivered media, compare track presence and duration, and inspect samples across the timeline against the source. Report the smallest passing candidate tested, exact byte savings, lossy changes and practical playback constraints. Save standalone files in their requested usable format when no archive was requested.

## Preservation classes

- A bit-exact — round-trip SHA-256 of payload equals source. Default for signed, encrypted, unknown binary, executables, forensic images, opaque formats.
- B content-exact — container bytes may change; decoded content must match (PNG pixels, FLAC PCM, jpegtran coefficients, ZIP members).
- C semantically lossless — structure may change if meaning and required function remain. Stronger validation. Conservative by default.

Pick the more conservative class when unsure.

## Workflow (mandatory)

1. Parse flags. Record requested container and profile.
2. Copy inputs into a fresh tree. Never edit the sole source (`input-originals/`, `working/`, `compressed-files/`, `validation/`).
3. Recursively inventory. Magic/signature first, extension second. Hash SHA-256. Detect archives, packages, encryption, signatures, sparsity, hard links.
4. Treat transport archives as unpackable (ZIP Slip, bombs, absolute paths, symlinks out of tree). Treat OOXML/EPUB/JAR/APK/ODF as native packages — do not flatten.
5. Classify each file A/B/C. Enumerate safe candidates including the unchanged original c0.
6. Tournament. Run eligible tools. Reject failed validation, growth, or uncertain compatibility. Select argmin bytes among passing candidates.
7. Deduplicate exact SHA-256 twins. Keep logical paths. Physical hard-link only when the output format supports it and behavior is unchanged.
8. Package once at the outer layer if a container was requested. No archive-in-archive unless the inner package is semantic (DOCX and similar).
9. Round-trip extract the final package. Compare member list and hashes to the manifest.
10. Write compression-manifest.json and compression-report.txt. Deliver the artifact.

```bash
python3 /root/.grok/server-skills/compression/scripts/compress.py \
  --input PATH \
  --out /workspace/artifacts/compressed-files \
  --container zip \
  --profile default
```

Read on demand

- references/profiles.md
- references/formats.md
- references/archives.md
- references/validation.md
- references/manifest.md
- scripts/compress.py

## Tool map (use if present)

Hash with sha256sum. PNG with oxipng, optipng, zopflipng, or pngcrush. JPEG with jpegtran only. PDF with qpdf --stream-data=compress. FLAC with flac -8 plus PCM compare. ZIP with zip -9 or 7z. 7z with -mx=9. TAR plus gzip/xz/zstd. SQLite VACUUM INTO on a copy. Identity with file, ffprobe, pdfinfo, identify.

If a tool is missing, skip that candidate. Use lossy tools only under the smallest-usable workflow or explicit authorization.

## Failure policy

If optimization fails, validation fails, output grows, or proof is missing — emit the original and record retained-unchanged. Compression failure must not lose data.

## Claims

Never say lossless without the matching test. Never say optimized when size did not fall. Never say smallest possible. Say smallest verified candidate tested. Measure bytes; do not estimate.

## Output

compressed-files/ (or .zip / .tar.gz / .tar.zst / .7z), compression-manifest.json, compression-report.txt.

Hand the user the package plus the aggregate numbers from the report. Do not dump the full JSON into chat.

## Delivery

Run this once, last, after every other section. Full contract: `interop/SKILL.md`.

1. Resolve the negative skill as the first existing directory among `/root/.grok/server-skills/negative` and `/home/workdir/.grok/skills/negative`.
2. Extract visible text from chat, the file, captions, filenames, and alt text.
3. Run `python3 <negative-root>/scripts/sweep_negative.py` on that text.
4. Exit 1 blocks delivery. Rewrite every hit with the replacement map so the sentence still reads as English and is tighter than the draft. Re-scan until CLEAN.
5. Do not delete a claim to hide a token. Do not leave a hole. Verbatim user source and the blocklist file itself are the only carve-outs.
