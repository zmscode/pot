# Suggestions

Advice, not rules. Act on one in code you're changing when the fix is cheap and clearer. A suggestion never blocks finishing and needs no exception to leave.

Keep this list short. A suggestion that proves itself everywhere may replace a rule in `rules.md`; one nobody acts on gets deleted.

- **Lines are 100 columns or fewer.** Let the formatter wrap; name a long expression.
- **Split compound assertions:** `assert(a); assert(b);`, not `assert(a and b)`, so a failure names the cause.
- **Simple, positive conditions.** Avoid `!(...)` and long `else if` chains; prefer an exhaustive `switch`/`match`.
- **Index, count and size are different quantities.** Name them so (`index`, `count`, `size_bytes`) and convert deliberately.
- **Explicit options at call sites.** No bare `true`/`false`/`null` arguments; use a named option or an enum.
- **Explicitly sized integers for data,** with checked conversions at the boundary.
- **Names carry meaning; units and qualifiers go last:** `latency_ms_max`, not `max_latency`. No abbreviations (`idx`, `cnt`, `buf`).
- **Comments explain why,** not what.
- **No new dependencies and no new TODOs** unless asked.
- **Ownership and lifetime are explicit.** Every resource has one owner that releases it; acquire and release are written next to each other.
- **Shared state is atomic or locked.**
- **Fuzz every parser of outside input,** and model-test data structures against a simple reference from a printed, replayable seed.
- **Mutation-test changed code** where a tool exists; a surviving mutant is behavior nothing checks.
