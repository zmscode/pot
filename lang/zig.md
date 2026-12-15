# Zig

Config: `config/zig/build.zig`, a drop-in that needs no edits (reads the name from `build.zig.zon`, finds `src/root.zig` and `src/main.zig`, tests in Debug and ReleaseSafe). `zig fmt` has no settings, and the compiler already rejects unused locals and shadowing. Exception comment: `// P<n> exception: <what> MAY <do>, because <why>. <It> MUST <stay true>.` (`rules.md`).

Run `zig version` first. Training data is mostly older Zig; read the std source (`zig env` gives `.std_dir`) before using an API you haven't confirmed.

## Check

```bash
zig build test    # with pot's build.zig: Debug, ReleaseSafe and zig fmt --check
python3 <pot>/check_exceptions.py .
```

Without pot's `build.zig`: `zig fmt --check .`, `zig build test`, and `zig build test -Doptimize=ReleaseSafe`. Ship `ReleaseSafe`.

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

## 0.17 API notes

Checked on 0.17.1. If the compiler disagrees, it is right: read the std source, and fix the stale note here.

- **`std.ArrayList(T)` is unmanaged:** `.empty` or `try .initCapacity(gpa, n)`, then `list.append(gpa, x)`, `list.deinit(gpa)`.
- **Enum and integer conversion** is `@fromBackingInt` and `@backingInt`.
- **`**` is gone:** `const filler: [n]u8 = @splat('x');`.
- **`std.builtin` is now `std.lang`.** Optimize modes are `std.lang.Optimize` (`.debug`, `.safe`, `.fast`, `.small`); `mode == .Debug` doesn't compile.
- **`std.mem.indexOf*` is `std.mem.find*`** (`find`, `findScalar`, `findAny`, `findPos`, `findLast`).
- **`main` can take `init: std.process.Init`:** `init.gpa`, `init.arena`, `init.io`, `init.minimal.args`.
- **File system calls take an `io`:** `std.Io.Dir.cwd().openDir(io, path, .{ .iterate = true })`.
- **`usingnamespace` and `async`/`await` are gone.**
- **Formatting:** `{t}` prints an enum tag. `std.mem.trimStart`/`trimEnd` replace `trimLeft`/`trimRight`.
- **Build:** `b.addTest(.{ .root_module = b.createModule(.{ ... }) })`; `b.addFmt` takes `LazyPath`s; forward arguments with `run.addPassthruArgs()`.
- **Processes:** `std.process.run(gpa, io, .{ .argv = argv })` returns `.term`; `term.success()`.
- **Fuzzing:** `fn (context, smith: *std.testing.Smith) anyerror!void`, drawing with `smith.slice`, `smith.value(T)` and `smith.eos()`. A `.corpus` entry seeds the fuzzer's choices, not your input bytes.
