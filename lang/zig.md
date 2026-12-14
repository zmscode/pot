# Zig

No config file: `zig fmt` has no settings, and the compiler already rejects unused locals and shadowing. Exception comment: `// P<n> exception: <reason>`.

Run `zig version` first. Training data is mostly older Zig; read the std source (`zig env` gives `.std_dir`) before using an API you haven't confirmed.

## Check

```bash
zig fmt --check .
zig build test
zig build test -Doptimize=ReleaseSafe
```

Ship `ReleaseSafe`. If `build.zig` picks its own modes, its test step must cover `ReleaseSafe`.

## Rules

**P1.** No recursion, including `@call(.always_tail, ...)`. Comptime-only code may recurse. Keep `defer`/`errdefer` bodies to one statement, no branches.
Check: review.

**P2.** `while` needs a bound: a constant, or asserted before the loop. `std.ArrayList` and friends get a capacity in setup; check it before each append and return `error.QueueFull` (or similar) at the limit.
Check: review.

**P3.** Only setup functions (`init`, `create`, `setup`) take a `std.mem.Allocator`. Elsewhere no global allocator (`std.heap.page_allocator`, `smp_allocator`). Name allocators for what they are: `gpa` when you must free, `arena` when it all goes at once. No stack arrays over 4 KiB; build large test fixtures at comptime.
Check: review; `std.testing.allocator` fails tests that leak.

**P4.** Check: review (60 lines).

**P5.** `std.debug.assert(x)` is `if (!x) unreachable`: a panic in Debug and ReleaseSafe, **undefined behavior in ReleaseFast/ReleaseSmall**. Its argument is evaluated in every mode. A check that must hold in every mode is `if (!ok) @panic("why")`. Compile-time relationships: `comptime { assert(a < b); }`.
Check: review.

**P6.** Mutable global state is a container-level `var`: needs a P6 exception.
Check: compiler (unused locals, shadowing, never-mutated `var`).

**P7.** No `catch {}`, no `else => {}` in an error switch, no `_ = fallible();` without a comment. `catch unreachable` needs a proof comment. Every `pub fn` except `main` returns an explicit error set (`error{QueueFull}!void`, not `!void`). Prove `errdefer` cleanup with `std.testing.checkAllAllocationFailures`.
Check: review; the allocation-failure test.

**P8.** Reflection is `@typeInfo`, `@Type`, `@field`: avoid outside a module for it. Prefer a concrete type or `comptime T: type` to `anytype`. No `@import("build_options")` unless asked. Translate C with `b.addTranslateC`, not `@cImport`.
Check: review.

**P9.** Slices, not `[*]T`; `[*c]T` only at the C boundary. No `**T`. `@ptrCast`, `@intFromPtr`, `@ptrFromInt`, `@alignCast` each need a P9 exception. No `*const fn` dispatch; `std`'s `Allocator`, `Io` and `Writer` are vtables: accept them, don't build more.
Check: review.

**P10.** Tests pass in Debug and ReleaseSafe. The root test calls `std.testing.refAllDecls(@This())`, since Zig compiles only what's used. Model tests seed from `std.testing.random_seed`; fuzz with `std.testing.fuzz`.
Check: the commands above.

## Notes

- Convert `usize` at boundaries with `@intCast` after asserting the value fits. Use `@divExact`/`@divFloor`/`std.math.divCeil` when rounding matters.
- Put `defer x.deinit(gpa);` or `errdefer` on the line after the acquisition.
- Naming: `camelCase` functions, `TitleCase` types, `snake_case` everything else.
