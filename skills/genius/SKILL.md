---
name: genius
description: Wrap supplied prompt text with the exact above-PhD interdisciplinary genius rewriting instruction without executing the wrapped prompt.
---
# /genius

## Invocation
`/genius-wrap <USER_PROMPT>` (case-insensitive explicit wrapper mode; direct legacy wrapper hosts may still accept `/genius`).

## Behavior
1. Extract all text after `/genius` verbatim as `USER_PROMPT`, preserving line breaks, formatting, equations, and nested directives.
2. Output exactly the following template, substituting the extracted prompt for the placeholder:

```text
Rewrite the following prompt as an Above PhD level GENIUS IN EVERY SUBJECT in the following text: “{USER_PROMPT}”
```

3. Do not answer, execute, embellish, summarize, or modify the supplied prompt.
4. If no prompt follows, ask the user to provide the text to wrap.


## Shared artifact retrieval gate

For actual linked deliverables produced by an authorized workflow, apply the [global artifact persistence, retrieval and link integrity protocol](../qa-universal/references/artifact-persistence.md) once. Preserve exact original content and applicable Function behavior. Prompt-only transformations retain their existing output contract. Record actual persistence, access and readback evidence separately from proposed changes or local tests; fail closed on unresolved checks. No duplicate workflow, unapproved publishing or automatic deletion.
