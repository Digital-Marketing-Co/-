# Case-sensitive compatibility register

- `genius-refine` interactive improvement and `genius` verbatim wrapper: distinct; use GENIUS-WRAP or GS/GENIUS-REFINE, independent of case.
- `final` and `final-directive`: both source contracts retained as companion references; no filesystem-order dispatch.
- `god` and `god-master`: both source contracts retained with case-insensitive distinct identities and shared execution.

Case-insensitive filesystems require a collision-safe export mapping. No destructive renames or alias removal. Status: semantic inspection only; runtime dispatch unverified.
