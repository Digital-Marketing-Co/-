# CASE modes (/case; formerly /format)

Every short code and long name is case-insensitive. Hyphens, underscores, and spaces inside a long name are ignored when matching.

By default the transformer replaces separator characters (`-`, `_`, `•`, `|`, `~`, `\`, `/`, dashes, and common punctuation) with a single space. Pass any keep flag (`-nstrips`, `-strip`, `-rmsprtrs`, `-remove`, `-rmsprtr`, `--keep`) to leave them in place.

| Canonical | Accepts | Result |
| --- | --- | --- |
| `PC` | `PC`, `Proper`, `Proper Case`, `ProperCase`, `Proper-Case` | First letter of each word uppercase. Remaining letters in that word lowercase. Whitespace and (when kept) punctuation stay put. |
| `UC` | `UC`, `UPPERCASE`, `Upper Case`, `AC`, `All Caps`, `AllCaps`, `Caps` | Every letter uppercase. |
| `LC` | `LC`, `lowercase`, `Lower Case`, `Lower` | Every letter lowercase. |
| `SC` | `SC`, `smallcaps`, `Small Caps`, `SmallCaps`, `small-caps` | Existing capital letters remain. Lowercase letters become Unicode small capitals. |

## Unicode small capitals used by `SC`

| Source | Glyph | Code |
| --- | --- | --- |
| a | ᴀ | U+1D00 |
| b | ʙ | U+0299 |
| c | ᴄ | U+1D04 |
| d | ᴅ | U+1D05 |
| e | ᴇ | U+1D07 |
| f | ꜰ | U+A730 |
| g | ɢ | U+0262 |
| h | ʜ | U+029C |
| i | ɪ | U+026A |
| j | ᴊ | U+1D0A |
| k | ᴋ | U+1D0B |
| l | ʟ | U+029F |
| m | ᴍ | U+1D0D |
| n | ɴ | U+0274 |
| o | ᴏ | U+1D0F |
| p | ᴘ | U+1D18 |
| q | ǫ | U+01EB |
| r | ʀ | U+0280 |
| s | ꜱ | U+A731 |
| t | ᴛ | U+1D1B |
| u | ᴜ | U+1D1C |
| v | ᴠ | U+1D20 |
| w | ᴡ | U+1D21 |
| x | x | no dedicated small-cap; keep `x` |
| y | ʏ | U+028F |
| z | ᴢ | U+1D22 |

Non-Latin letters without an available small-cap mapping retain their lowercase form. Existing capitals are preserved. Digits and emoji are preserved; separator behavior is controlled by the keep flag.
