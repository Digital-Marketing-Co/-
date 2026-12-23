# Changelog

## 2026-12-23
- Rename the Function to CASE; use /case as the preferred command and retain /format as a legacy alias. Existing transformer behavior and modes are unchanged.

## 2026-11-28
- SC mode now preserves existing capital letters and converts only lowercase letters to Unicode small capitals (e.g. HoloPhone → HᴏʟᴏPʜᴏɴᴇ).
- Updated transform_word logic, self-tests, SKILL.md, and modes.md.
- Bumped skill version to 1.3.

## 2026-10-11
- Changed default behavior from stripping hyphens/specials to replacing separator characters (`-`, `_`, `•`, `|`, `~`, `\`, `/`, dashes, common punctuation) with a single space.
- Keep flags continue to preserve original separators unchanged.
- Updated self-tests, SKILL.md, and modes.md.
- Bumped skill version to 1.2.
