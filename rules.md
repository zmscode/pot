# Power of Ten

Ten rules for code that must not fail, from Gerard Holzmann's [Power of Ten](https://spinroot.com/gerard/pdf/P10.pdf) (NASA/JPL), with parts of TigerBeetle's [TigerStyle](https://github.com/tigerbeetle/tigerbeetle/blob/main/docs/TIGER_STYLE.md). They hold in every language; `lang/<language>.md` says how each one reads there and which tool checks it.

There are ten, and only ten. A new idea replaces a rule or goes in `suggestions.md`.

**Priorities:** safety, then performance, then developer experience. When unsure, choose the simpler code.

## The rules

### P1. Simple control flow, no recursion

**Why:** recursion makes stack depth unbounded, and tools can't prove it ends.

- No recursion, direct or indirect. Walk recursive data with a loop over an explicit stack of fixed size.
- No exceptions or panics as control flow, and no jumps that escape more than one loop.

### P2. Every loop, queue and buffer has a fixed upper bound

**Why:** a bound turns a hang into a crash that names the bug.

- A loop over a collection or a closed range is bounded. Any other loop's bound is a named constant, or asserted before the loop. Running out of it is an error, not a reason to keep going.
- Limit everything: queues, buffers, retries, connections, concurrent tasks, message sizes, path lengths. At the limit, return an error; never grow.
- The one endless loop allowed is a top-level event or server loop, with a P2 exception.

### P3. No allocation after initialization

**Why:** run-time allocation makes timing unpredictable and can fail mid-operation.

- Compute the worst case, reserve it during setup, and never allocate again. Prefer fixed-size arrays.
- Only setup code allocates. **The name is a promise:** `setupAndRun` allocates while running; split it.
- No large arrays on the stack (over about 4 KiB): put them in the struct that owns them.
- In garbage-collected languages, read this as: collections are created in setup with their bound and never grow past it.
- Short-lived tools (scripts, CLIs that exit) may allocate freely, with a file-wide P3 exception.

### P4. Functions are 60 lines or fewer

**Why:** a function that fits on one screen can be checked as a unit.

- Count from the signature to the closing brace.
- To split, keep control flow and state changes in the parent; move straight-line work into helpers that compute and return.

### P5. Assertions: two per function on average, none filler

**Why:** an assertion turns a hidden bug into a crash where things first went wrong.

- Each non-trivial function asserts something that could be false about its arguments, result or state.
- **No filler:** an assertion that can't fail (unsigned `>= 0`, a value set on the line above) doesn't count.
- No side effects in assertions. Assertions stay on in the build that ships.
- **Assertions catch programmer errors; errors handle bad input.** Never assert on data from files, the network, users or the environment.
- Types that make a bad state unrepresentable (an enum, a validated newtype) count as assertions.
- Tests are exempt: they check with expectations.

### P6. Smallest possible scope; no mutable globals

**Why:** the fewer variables in scope, the fewer things can be wrong at any line.

- Prefer constants. Declare each variable just before first use, in the narrowest block.
- No mutable global state without a P6 exception. Pass state in.
- Private by default. Store a value once; don't keep copies that can drift.

### P7. Handle every error; validate every input

**Why:** most catastrophic failures come from mishandled non-fatal errors.

- Never discard an error or a return value silently. A deliberate discard carries a comment saying why it's safe.
- No force-unwraps, no empty `catch`, no catch-all handlers except at a top-level boundary.
- Validate input at public boundaries, ideally by parsing into a type that can't hold a bad value.
- A failed operation leaves nothing behind: do the work that can fail first, then change state.

### P8. No metaprogramming beyond the simple

**Why:** generated and reflective code is hard to read and impossible for tools to check. This is Holzmann's preprocessor rule.

- No `eval`, reflection or code generation outside a module that exists for it, with a file-wide P8 exception.
- Simple generics are fine; computation in the type system is not.
- No feature flags or build variants unless asked: each doubles the configurations to test.

### P9. One level of indirection; no function-pointer dispatch

**Why:** each level of indirection can dangle, alias or be null, and tools can't follow it.

- At most one level of pointers. Link objects by index into an array, not by pointer or reference cycles.
- No dispatch tables of functions or hand-written vtables: dispatch with an enum and an exhaustive `switch`/`match`. Passing a callback in plain sight (`map`, `sort`, an event handler) is fine.
- No unchecked casts or escape hatches (`any`, `unsafe`, pointer casts) without a P9 exception.

### P10. Zero warnings, every check, every build

**Why:** a check that isn't run every time doesn't count.

- All compiler warnings and the strictest practical lint level are on, and clean. Warnings are errors.
- Tests pass in debug and in the release build that ships (with assertions and overflow checks on).
- Code that confuses a tool is rewritten until the tool is satisfied.
- Each test says at the top what it checks and how.

Each behavior change gets the tests that apply:

- **Limits:** empty, one, exactly full, one past full, and the longest legal input.
- **Invalid input:** each error the code can return.
- **Allocation failure:** setup that allocates more than once fails each allocation in turn, leaking nothing.
- **Bounded memory:** each hot path in the language's no-allocation test (P3; `config/<language>/`).
- **Model:** random operations on a data structure, from a printed, replayable seed, compared with a simple model.
- **Fuzz:** every parser or decoder of outside input. Fuzzing never replaces the limit tests.
- **Failure paths:** inject each failure (a writer that fails after N bytes, a missing directory, a truncated file) and check what happens next. Setting a state field by hand tests the field, not the path.
- **Durability:** after a crash, every acknowledged write survived.
- **Data and structure:** writing a collection out writes every item, and a reload has every item.

## Workflow

**Before writing code**

- Read the code around your change: its limits (`*_max`), error types, assertions and owners. Follow them.
- **Decide limits and owners first.** Every loop, queue and buffer gets a named maximum, and every resource an owner, before you write it.

**While writing code**

- Write the assertions with the code: what must be true on entry, and what is true on exit.
- Add a test with each behavior change, including one with invalid input.
- Run the language's fast check (its formatter and linter) as you go, not only at the end.

**Before you say you're done**

- Run the language's check commands (`lang/<language>.md`). They MUST pass. If you can't run them, say so; never claim they passed.
- Go through the checklist at the end of this file and write the summary.

## Exceptions

When a rule can't be met, the code MUST say so, on the line or in the comment block directly above it:

```
// P2 exception: this loop MAY run without a bound, because it is the server's event loop.
// It MUST return when the process receives SIGTERM.
```

- **Marker:** the comment starts with `P<n> exception: `, spelt exactly so. One comment, one rule.
- **Wording:** every exception has three parts, with the key words in capitals:
  - `MAY`: what this code is allowed to do that the rule forbids.
  - `because`: why the rule can't be met. "Needed for this to work" is not a reason.
  - `MUST` or `MUST NOT`: what has to stay true for the code to be safe. Someone changing the code checks their change against it, so name a condition they can check.
- `MUST`, `MUST NOT`, `SHOULD`, `SHOULD NOT` and `MAY` in capitals mean what [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119) says, and only in capitals ([RFC 8174](https://www.rfc-editor.org/rfc/rfc8174)). Never write `MAY NOT`: it can be read as "might not" or as "must not".
- File-wide: `P<n> exception (this file): ` near the top of the file, only when the whole file is the exception.
- A lint waiver (`#[expect]`, `noqa`, `swift-format-ignore` and the like) needs an exception on it, for the rule the lint enforces.
- `check_exceptions.py` checks all of this, and finds endless loops, lint waivers and some unchecked casts with no exception. It can't tell whether a reason is true, or find every break: those are for review.
- A proof is not an exception: code that assumes something can't happen (`unreachable`, a discarded error) carries a comment saying what was checked, and where.
- Never add an exception before trying to meet the rule. List every new one in your summary.

## Never weaken a check

Don't delete an assertion, raise a limit, add an exception to get past a finding, loosen lint config, or skip a hook (`--no-verify`). If a check seems wrong, stop and ask.

## Scope

Apply the rules to code you add or change. Don't refactor untouched code to comply: fix a break in a function you're changing if the fix is small, otherwise list it in your summary.

## Before you finish

- [ ] No recursion. Every loop, queue and buffer has a named limit. Only setup allocates.
- [ ] Every function is 60 lines or fewer, with real assertions.
- [ ] Outside input is checked with errors; every error is handled.
- [ ] The language's check commands (`lang/<language>.md`) pass, run after your last change.
- [ ] `check_exceptions.py` passes on the files you changed.
- [ ] No new exceptions, dependencies or TODOs you haven't listed.

Summary:

```markdown
**Changed:** <what and why>
**Verified:** <commands run and their result>
**Exceptions added:** <P<n>, file:line, reason>, or "none"
**Rule breaks left alone:** <P<n>, file:line>, or "none"
```
